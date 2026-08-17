import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useEffect } from 'react';
import { dashboardApi } from '@api/dashboardApi';
import { websocketService } from '@services/websocketService';

export const DASHBOARD_QUERY_KEY = ['dashboard-summary'];

export const useDashboard = () => {
  const queryClient = useQueryClient();

  const query = useQuery({
    queryKey: DASHBOARD_QUERY_KEY,
    queryFn: dashboardApi.getSummary,
    refetchInterval: 30000,
  });

  useEffect(() => {
    const unsubscribers = [
      websocketService.onEvent('unauthorized_vehicle', () => {
        queryClient.invalidateQueries({ queryKey: DASHBOARD_QUERY_KEY });
      }),
      websocketService.onEvent('authorized_vehicle', () => {
        queryClient.invalidateQueries({ queryKey: DASHBOARD_QUERY_KEY });
      }),
      websocketService.onEvent('vehicle_detected', () => {
        queryClient.invalidateQueries({ queryKey: DASHBOARD_QUERY_KEY });
      }),
      websocketService.onEvent('system_status', () => {
        queryClient.invalidateQueries({ queryKey: DASHBOARD_QUERY_KEY });
      }),
      websocketService.onEvent('camera_status', () => {
        queryClient.invalidateQueries({ queryKey: DASHBOARD_QUERY_KEY });
      }),
    ];
    return () => unsubscribers.forEach(u => u());
  }, [queryClient]);

  return query;
};
