import React from 'react';
import { View, Text, StyleSheet } from 'react-native';
import Icon from 'react-native-vector-icons/MaterialCommunityIcons';
import { colors, radius, spacing, typography } from '@theme/index';
import { CameraConnectionStatus } from '@types/camera';

interface CameraStatusProps {
  online: boolean;
  cameraStatus: CameraConnectionStatus;
  cameraName?: string;
}

const cameraStatusMeta: Record<CameraConnectionStatus, { label: string; color: string }> = {
  online: { label: 'Camera Connected', color: colors.success },
  offline: { label: 'Camera Offline', color: colors.danger },
  connecting: { label: 'Connecting…', color: colors.warning },
  error: { label: 'Camera Error', color: colors.danger },
};

export const CameraStatus: React.FC<CameraStatusProps> = ({ online, cameraStatus, cameraName }) => {
  const cam = cameraStatusMeta[cameraStatus];

  return (
    <View style={styles.row}>
      <View style={styles.item}>
        <View style={[styles.dot, { backgroundColor: online ? colors.success : colors.danger }]} />
        <Text style={styles.text}>{online ? 'System Online' : 'System Offline'}</Text>
      </View>
      <View style={styles.divider} />
      <View style={styles.item}>
        <Icon name="cctv" size={15} color={cam.color} style={{ marginRight: spacing.xs }} />
        <Text style={styles.text}>{cameraName ? `${cam.label} · ${cameraName}` : cam.label}</Text>
      </View>
    </View>
  );
};

const styles = StyleSheet.create({
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: colors.surfaceCard,
    borderRadius: radius.md,
    borderWidth: 1,
    borderColor: colors.border,
    paddingVertical: spacing.md,
    paddingHorizontal: spacing.lg,
  },
  item: { flexDirection: 'row', alignItems: 'center', flexShrink: 1 },
  dot: { width: 8, height: 8, borderRadius: 4, marginRight: spacing.sm },
  divider: { width: 1, height: 16, backgroundColor: colors.border, marginHorizontal: spacing.lg },
  text: { ...typography.bodyStrong, color: colors.textPrimary, flexShrink: 1 },
});
