import React, { useCallback, useState } from 'react';
import { View, Text, StyleSheet, Image, ScrollView, LayoutChangeEvent } from 'react-native';
import Icon from 'react-native-vector-icons/MaterialCommunityIcons';
import { ScreenContainer } from '@components/ScreenContainer';
import { StatusBadge } from '@components/StatusBadge';
import { ConfidenceBadge } from '@components/ConfidenceBadge';
import { EmptyState } from '@components/EmptyState';
import { colors, radius, spacing, typography, elevation } from '@theme/index';
import { useWebSocketEvent, useWebSocketState } from '@hooks/useWebSocket';
import { Detection } from '@types/detection';
import { WSCameraStatusPayload, WSVehicleEventPayload } from '@types/websocket';
import { CameraConnectionStatus } from '@types/camera';
import { DetectionOverlay } from './DetectionOverlay';
import { formatTime } from '@utils/dateUtils';
import { resolveMediaUrl } from '@utils/mediaUrl';

export const LiveMonitoringScreen: React.FC = () => {
  const wsState = useWebSocketState();
  const [detection, setDetection] = useState<Detection | null>(null);
  const [frameSize, setFrameSize] = useState({ width: 0, height: 0 });
  const [cameraStatus, setCameraStatus] = useState<CameraConnectionStatus | null>(null);

  const handleVehicleEvent = useCallback((msg: WSVehicleEventPayload) => {
    if (
      msg.event !== 'vehicle_detected' &&
      msg.event !== 'authorized_vehicle' &&
      msg.event !== 'unauthorized_vehicle'
    ) {
      return;
    }

    setDetection(prev => ({
      id: `${msg.timestamp}-${msg.plateNumber}-${msg.event}`,
      plateNumber: msg.plateNumber,
      ownerName: msg.ownerName ?? prev?.ownerName,
      vehicleType: msg.vehicleType ?? prev?.vehicleType ?? 'car',
      vehicleConfidence: msg.vehicleConfidence ?? prev?.vehicleConfidence ?? 0,
      ocrConfidence: msg.confidence ?? prev?.ocrConfidence ?? 0,
      zone: msg.zone ?? prev?.zone ?? 'Reserved Parking',
      authorized: msg.event === 'authorized_vehicle',
      cameraName: msg.cameraName ?? prev?.cameraName ?? 'Main Parking Camera',
      imageUrl: resolveMediaUrl(msg.imageUrl) ?? prev?.imageUrl,
      plateImageUrl: resolveMediaUrl(msg.plateImageUrl) ?? prev?.plateImageUrl,
      timestamp: msg.timestamp,
      boundingBox: msg.boundingBox ?? prev?.boundingBox,
      zonePolygon: msg.zonePolygon ?? prev?.zonePolygon,
    }));
  }, []);

  const handleCameraStatus = useCallback((msg: WSCameraStatusPayload) => {
    if (msg.event === 'camera_status') {
      setCameraStatus(msg.status);
    }
  }, []);

  useWebSocketEvent('vehicle_detected', handleVehicleEvent as any);
  useWebSocketEvent('authorized_vehicle', handleVehicleEvent as any);
  useWebSocketEvent('unauthorized_vehicle', handleVehicleEvent as any);
  useWebSocketEvent('camera_status', handleCameraStatus as any);

  const onFrameLayout = useCallback((e: LayoutChangeEvent) => {
    const { width, height } = e.nativeEvent.layout;
    setFrameSize({ width, height });
  }, []);

  const feedLive = wsState === 'open';
  const cameraOnline =
    cameraStatus === 'online' || (cameraStatus == null && feedLive);

  return (
    <ScreenContainer>
      <ScrollView contentContainerStyle={styles.scroll}>
        <View style={styles.header}>
          <View>
            <Text style={styles.eyebrow}>LIVE MONITORING</Text>
            <Text style={styles.title}>{detection?.cameraName ?? 'Main Parking Camera'}</Text>
          </View>
          <StatusBadge
            label={
              !feedLive
                ? wsState === 'connecting'
                  ? 'Connecting'
                  : 'Feed Offline'
                : cameraOnline
                ? 'Camera Connected'
                : 'Camera Offline'
            }
            tone={
              feedLive && cameraOnline
                ? 'success'
                : wsState === 'connecting'
                ? 'warning'
                : 'danger'
            }
          />
        </View>

        <View style={styles.frame} onLayout={onFrameLayout}>
          {detection?.imageUrl ? (
            <Image source={{ uri: detection.imageUrl }} style={StyleSheet.absoluteFill} resizeMode="cover" />
          ) : (
            <View style={styles.framePlaceholder}>
              <Icon name="cctv" size={32} color={colors.textTertiary} />
              <Text style={styles.framePlaceholderText}>
                {feedLive ? 'Awaiting next frame…' : 'Camera feed unavailable'}
              </Text>
            </View>
          )}
          {frameSize.width > 0 && (
            <DetectionOverlay detection={detection} width={frameSize.width} height={frameSize.height} />
          )}
          <View style={styles.frameBadge}>
            <View style={[styles.liveDot, { backgroundColor: feedLive ? colors.danger : colors.textTertiary }]} />
            <Text style={styles.frameBadgeText}>{feedLive ? 'LIVE' : 'IDLE'}</Text>
          </View>
        </View>

        {detection ? (
          <View style={styles.detailsCard}>
            <View style={styles.detailsHeader}>
              <Text style={styles.sectionLabel}>DETECTED VEHICLE</Text>
              <StatusBadge
                label={detection.authorized ? 'AUTHORIZED' : 'UNAUTHORIZED'}
                tone={detection.authorized ? 'success' : 'danger'}
              />
            </View>

            <View style={styles.fieldRow}>
              <View style={styles.field}>
                <Text style={styles.fieldLabel}>Type</Text>
                <Text style={styles.fieldValue}>{capitalize(detection.vehicleType)}</Text>
              </View>
              <View style={styles.field}>
                <Text style={styles.fieldLabel}>License Plate</Text>
                <Text style={styles.fieldValuePlate}>{detection.plateNumber}</Text>
              </View>
            </View>

            <View style={styles.fieldRow}>
              <View style={styles.field}>
                <Text style={styles.fieldLabel}>Parking Zone</Text>
                <Text style={styles.fieldValue}>{detection.zone}</Text>
              </View>
              <View style={styles.field}>
                <Text style={styles.fieldLabel}>Detected</Text>
                <Text style={styles.fieldValue}>{formatTime(detection.timestamp)}</Text>
              </View>
            </View>

            {!!detection.ownerName && (
              <View style={styles.fieldRow}>
                <View style={styles.field}>
                  <Text style={styles.fieldLabel}>Owner</Text>
                  <Text style={styles.fieldValue}>{detection.ownerName}</Text>
                </View>
              </View>
            )}

            <View style={styles.confidenceRow}>
              <ConfidenceBadge label="Vehicle Confidence" value={detection.vehicleConfidence} />
              <ConfidenceBadge label="OCR Confidence" value={detection.ocrConfidence} />
            </View>
          </View>
        ) : (
          <View style={styles.emptyWrap}>
            <EmptyState
              icon="motion-sensor"
              title="Monitoring for vehicles"
              subtitle="Detection details will appear here in real time as the AI analyzes the camera feed."
            />
          </View>
        )}
      </ScrollView>
    </ScreenContainer>
  );
};

const capitalize = (s: string) => (s ? s.charAt(0).toUpperCase() + s.slice(1) : s);

const styles = StyleSheet.create({
  scroll: { padding: spacing.lg, paddingBottom: spacing.xxxl },
  header: { flexDirection: 'row', alignItems: 'flex-start', justifyContent: 'space-between', marginBottom: spacing.lg },
  eyebrow: { ...typography.overline, color: colors.primaryText },
  title: { ...typography.headline, color: colors.textPrimary, marginTop: 2 },
  frame: {
    width: '100%', aspectRatio: 16 / 9, borderRadius: radius.lg, overflow: 'hidden',
    backgroundColor: colors.surfaceCard, borderWidth: 1, borderColor: colors.border,
    ...elevation.card,
  },
  framePlaceholder: { flex: 1, alignItems: 'center', justifyContent: 'center' },
  framePlaceholderText: { ...typography.caption, color: colors.textTertiary, marginTop: spacing.sm },
  frameBadge: {
    position: 'absolute', top: spacing.md, left: spacing.md,
    flexDirection: 'row', alignItems: 'center', backgroundColor: colors.overlay,
    paddingHorizontal: spacing.md, paddingVertical: spacing.xs, borderRadius: radius.pill,
  },
  liveDot: { width: 6, height: 6, borderRadius: 3, marginRight: spacing.xs },
  frameBadgeText: { ...typography.overline, color: '#fff' },
  detailsCard: {
    marginTop: spacing.lg, backgroundColor: colors.surfaceCard, borderRadius: radius.lg,
    borderWidth: 1, borderColor: colors.border, padding: spacing.lg, ...elevation.card,
  },
  detailsHeader: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', marginBottom: spacing.lg },
  sectionLabel: { ...typography.overline, color: colors.textTertiary },
  fieldRow: { flexDirection: 'row', marginBottom: spacing.lg },
  field: { flex: 1 },
  fieldLabel: { ...typography.caption, color: colors.textTertiary, marginBottom: 2 },
  fieldValue: { ...typography.bodyStrong, color: colors.textPrimary },
  fieldValuePlate: { ...typography.mono, fontSize: 16, color: colors.textPrimary },
  confidenceRow: { flexDirection: 'row', gap: spacing.lg, marginTop: spacing.xs },
  emptyWrap: { marginTop: spacing.lg, backgroundColor: colors.surfaceCard, borderRadius: radius.lg, borderWidth: 1, borderColor: colors.border },
});
