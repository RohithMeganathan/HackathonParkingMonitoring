import React from 'react';
import { View, Text, StyleSheet, Image, Pressable } from 'react-native';
import Icon from 'react-native-vector-icons/MaterialCommunityIcons';
import { colors, radius, spacing, typography, elevation } from '@theme/index';
import { AlertItem } from '@types/alert';
import { formatDateTime } from '@utils/dateUtils';
import { formatPlateDisplay } from '@utils/plateUtils';
import { StatusBadge } from './StatusBadge';

interface AlertCardProps {
  alert: AlertItem;
  onPress: () => void;
}

const statusMeta: Record<AlertItem['status'], { label: string; tone: 'danger' | 'warning' | 'success' }> = {
  active: { label: 'Unauthorized', tone: 'danger' },
  acknowledged: { label: 'Acknowledged', tone: 'warning' },
  resolved: { label: 'Resolved', tone: 'success' },
};

export const AlertCard: React.FC<AlertCardProps> = ({ alert, onPress }) => {
  const meta = statusMeta[alert.status];
  const isActive = alert.status === 'active';

  return (
    <Pressable
      onPress={onPress}
      style={({ pressed }) => [
        styles.card,
        isActive && styles.cardActive,
        pressed && styles.pressed,
      ]}
    >
      <View style={styles.imageWrap}>
        {alert.imageUrl ? (
          <Image source={{ uri: alert.imageUrl }} style={styles.image} resizeMode="cover" />
        ) : (
          <View style={styles.imagePlaceholder}>
            <Icon name="car" size={22} color={colors.textTertiary} />
          </View>
        )}
      </View>

      <View style={styles.content}>
        {isActive && <Text style={styles.unauthorizedLabel}>UNAUTHORIZED VEHICLE</Text>}
        <View style={styles.headerRow}>
          {isActive && <Icon name="alert" size={14} color={colors.danger} style={{ marginRight: spacing.xs }} />}
          <Text style={styles.plate}>{formatPlateDisplay(alert.plateNumber)}</Text>
        </View>
        <Text style={styles.zone} numberOfLines={1}>{alert.cameraName}</Text>
        <View style={styles.metaRow}>
          <Icon name="clock-outline" size={12} color={colors.textTertiary} />
          <Text style={styles.metaText}>
            {formatDateTime(alert.lastSeenAt || alert.detectedAt)}
          </Text>
          <View style={styles.metaDot} />
          <Text style={styles.metaText}>OCR {Math.round(alert.ocrConfidence * 100)}%</Text>
        </View>
        {(alert.sightingCount ?? 1) > 1 && (
          <Text style={styles.stillPresent}>
            Still present · seen {alert.sightingCount} times
          </Text>
        )}
        {alert.violationsToday > 1 && (
          <Text style={styles.violations}>Violations Today: {alert.violationsToday}</Text>
        )}
      </View>

      <View style={styles.trailing}>
        <StatusBadge label={meta.label} tone={meta.tone} compact />
        <Icon name="chevron-right" size={20} color={colors.textTertiary} style={{ marginTop: spacing.sm }} />
      </View>
    </Pressable>
  );
};

const styles = StyleSheet.create({
  card: {
    flexDirection: 'row',
    backgroundColor: colors.surfaceCard,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: colors.border,
    padding: spacing.md,
    marginBottom: spacing.md,
    ...elevation.card,
  },
  cardActive: { borderColor: colors.danger + '55', backgroundColor: colors.dangerMuted + '33' },
  pressed: { opacity: 0.85 },
  imageWrap: { width: 64, height: 64, borderRadius: radius.md, overflow: 'hidden', marginRight: spacing.md },
  image: { width: '100%', height: '100%' },
  imagePlaceholder: {
    width: '100%', height: '100%', backgroundColor: colors.surfaceElevated,
    alignItems: 'center', justifyContent: 'center',
  },
  content: { flex: 1, justifyContent: 'center' },
  unauthorizedLabel: { ...typography.overline, color: colors.dangerText, marginBottom: 2 },
  headerRow: { flexDirection: 'row', alignItems: 'center' },
  plate: { ...typography.mono, color: colors.textPrimary },
  zone: { ...typography.body, color: colors.textSecondary, marginTop: 2 },
  metaRow: { flexDirection: 'row', alignItems: 'center', marginTop: spacing.xs },
  metaText: { ...typography.caption, color: colors.textTertiary, marginLeft: spacing.xs },
  metaDot: { width: 3, height: 3, borderRadius: 2, backgroundColor: colors.textTertiary, marginHorizontal: spacing.sm },
  stillPresent: { ...typography.caption, color: colors.warningText, marginTop: spacing.xs },
  violations: { ...typography.caption, color: colors.warningText, marginTop: spacing.xs },
  trailing: { alignItems: 'flex-end', justifyContent: 'space-between' },
});
