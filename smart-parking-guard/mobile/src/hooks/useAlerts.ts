import { useQuery, useQueryClient, useMutation } from '@tanstack/react-query';
import { useEffect } from 'react';
import { alertApi } from '@api/alertApi';
import { websocketService } from '@services/websocketService';
import { notificationService } from '@services/notificationService';
import { resolveMediaUrl } from '@utils/mediaUrl';
import { AlertItem } from '@types/alert';
import { WSAlertUpdatedPayload, WSVehicleEventPayload } from '@types/websocket';

export const ALERTS_QUERY_KEY = ['alerts'];

export const useAlerts = () => {
  const queryClient = useQueryClient();

  const query = useQuery({
    queryKey: ALERTS_QUERY_KEY,
    queryFn: () => alertApi.list(),
  });

  useEffect(() => {
    const unsubUnauthorized = websocketService.onEvent('unauthorized_vehicle', payload => {
      if (payload.event !== 'unauthorized_vehicle') return;
      const msg = payload as WSVehicleEventPayload;
      const alertId = msg.alertId ?? `temp-${msg.timestamp}`;
      const cached = queryClient.getQueryData<AlertItem[]>(ALERTS_QUERY_KEY) ?? [];
      const existingOpen = cached.find(
        a =>
          a.plateNumber === msg.plateNumber &&
          (a.status === 'active' || a.status === 'acknowledged'),
      );
      const isNewIncident = !existingOpen;

      queryClient.setQueryData<AlertItem[]>(ALERTS_QUERY_KEY, prev => {
        const current = prev ?? [];
        const existing = current.find(
          a =>
            a.plateNumber === msg.plateNumber &&
            (a.status === 'active' || a.status === 'acknowledged'),
        );
        if (existing) {
          return current.map(a =>
            a.id === existing.id
              ? {
                  ...a,
                  lastSeenAt: msg.timestamp,
                  imageUrl: resolveMediaUrl(msg.imageUrl) ?? a.imageUrl,
                  plateImageUrl: resolveMediaUrl(msg.plateImageUrl) ?? a.plateImageUrl,
                }
              : a,
          );
        }
        const optimisticAlert: AlertItem = {
          id: String(alertId),
          plateNumber: msg.plateNumber,
          status: 'active',
          zone: msg.zone,
          cameraName: msg.cameraName ?? 'Primary Camera',
          detectedAt: msg.timestamp,
          lastSeenAt: msg.timestamp,
          sightingCount: 1,
          vehicleConfidence: msg.vehicleConfidence ?? 0,
          ocrConfidence: msg.confidence,
          violationsToday: 1,
          imageUrl: resolveMediaUrl(msg.imageUrl),
          plateImageUrl: resolveMediaUrl(msg.plateImageUrl),
        };
        const withoutDup = current.filter(a => a.id !== optimisticAlert.id);
        return [optimisticAlert, ...withoutDup];
      });

      if (isNewIncident) {
        notificationService.notify(
          'UNAUTHORIZED VEHICLE',
          `${msg.plateNumber} · ${msg.zone} · ${Math.round(msg.confidence * 100)}% confidence`,
          String(alertId),
        );
      }

      queryClient.invalidateQueries({ queryKey: ALERTS_QUERY_KEY });
    });

    const unsubUpdated = websocketService.onEvent('alert_updated', payload => {
      if (payload.event !== 'alert_updated') return;
      const msg = payload as WSAlertUpdatedPayload;
      queryClient.setQueryData<AlertItem[]>(ALERTS_QUERY_KEY, prev =>
        (prev ?? []).map(alert =>
          alert.id === String(msg.alertId)
            ? {
                ...alert,
                lastSeenAt: msg.lastSeenAt,
                sightingCount: msg.sightingCount,
                imageUrl: resolveMediaUrl(msg.imageUrl) ?? alert.imageUrl,
                plateImageUrl: resolveMediaUrl(msg.plateImageUrl) ?? alert.plateImageUrl,
              }
            : alert,
        ),
      );
      queryClient.invalidateQueries({ queryKey: ALERTS_QUERY_KEY });
      queryClient.invalidateQueries({ queryKey: ['alert', String(msg.alertId)] });
    });

    const unsubStatus = websocketService.onEvent('alert_status_changed', payload => {
      if (payload.event !== 'alert_status_changed') return;
      queryClient.setQueryData<AlertItem[]>(ALERTS_QUERY_KEY, prev =>
        (prev ?? []).map(alert =>
          alert.id === String(payload.alertId)
            ? { ...alert, status: payload.status }
            : alert,
        ),
      );
      queryClient.invalidateQueries({ queryKey: ALERTS_QUERY_KEY });
      queryClient.invalidateQueries({ queryKey: ['alert', String(payload.alertId)] });
    });

    return () => {
      unsubUnauthorized();
      unsubUpdated();
      unsubStatus();
    };
  }, [queryClient]);

  const acknowledge = useMutation({
    mutationFn: (id: string) => alertApi.acknowledge(id),
    onSuccess: (updated) => {
      queryClient.setQueryData<AlertItem[]>(ALERTS_QUERY_KEY, prev =>
        (prev ?? []).map(a => (a.id === updated.id ? updated : a)),
      );
      queryClient.setQueryData(['alert', updated.id], updated);
      queryClient.invalidateQueries({ queryKey: ALERTS_QUERY_KEY });
    },
  });

  const resolve = useMutation({
    mutationFn: (id: string) => alertApi.resolve(id),
    onSuccess: (updated) => {
      queryClient.setQueryData<AlertItem[]>(ALERTS_QUERY_KEY, prev =>
        (prev ?? []).map(a => (a.id === updated.id ? updated : a)),
      );
      queryClient.setQueryData(['alert', updated.id], updated);
      queryClient.invalidateQueries({ queryKey: ALERTS_QUERY_KEY });
    },
  });

  const all = query.data ?? [];
  const activeAlerts = all.filter(a => a.status === 'active');
  const acknowledgedAlerts = all.filter(a => a.status === 'acknowledged');
  const resolvedAlerts = all.filter(a => a.status === 'resolved');

  return {
    ...query,
    allAlerts: all,
    activeAlerts,
    acknowledgedAlerts,
    openAlerts: [...activeAlerts, ...acknowledgedAlerts],
    resolvedAlerts,
    acknowledge,
    resolve,
  };
};
