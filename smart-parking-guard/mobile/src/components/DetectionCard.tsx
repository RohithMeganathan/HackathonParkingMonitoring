import React from 'react';
import { View, Text, StyleSheet, Image } from 'react-native';
import Icon from 'react-native-vector-icons/MaterialCommunityIcons';
import { colors, radius, spacing, typography, elevation } from '@theme/index';
import { Detection } from '@types/detection';
import { formatTime } from '@utils/dateUtils';
import { StatusBadge } from './StatusBadge';

interface DetectionCardProps {
  detection: Detection;
}

export const DetectionCard: React.FC<DetectionCardProps> = ({ detection }) => {
  return (
    <View style={styles.card}>
      <Text style={styles.sectionLabel}>LATEST DETECTION</Text>
      <View style={styles.body}>
        <View style={styles.imageWrap}>
          {detection.imageUrl ? (
            <Image source={{ uri: detection.imageUrl }} style={styles.image} resizeMode="cover" />
          ) : (
            <View style={styles.imagePlaceholder}>
              <Icon name="car-side" size={26} color={colors.textTertiary} />
            </View>
          )}
        </View>

        <View style={styles.info}>
          <Text style={styles.plate}>{detection.plateNumber}</Text>
          {!!detection.ownerName && <Text style={styles.owner}>{detection.ownerName}</Text>}

          <View style={styles.row}>
            <StatusBadge
              label={detection.authorized ? 'Authorized' : 'Unauthorized'}
              tone={detection.authorized ? 'success' : 'danger'}
              compact
            />
            <Text style={styles.time}>{formatTime(detection.timestamp)}</Text>
          </View>

          <Text style={styles.confidence}>
            {Math.round(detection.vehicleConfidence * 100)}% confidence
          </Text>
        </View>
      </View>
    </View>
  );
};

const styles = StyleSheet.create({
  card: {
    backgroundColor: colors.surfaceCard,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: colors.border,
    padding: spacing.lg,
    ...elevation.card,
  },
  sectionLabel: { ...typography.overline, color: colors.textTertiary, marginBottom: spacing.md },
  body: { flexDirection: 'row' },
  imageWrap: { width: 88, height: 88, borderRadius: radius.md, overflow: 'hidden', marginRight: spacing.lg },
  image: { width: '100%', height: '100%' },
  imagePlaceholder: {
    width: '100%', height: '100%', backgroundColor: colors.surfaceElevated,
    alignItems: 'center', justifyContent: 'center',
  },
  info: { flex: 1, justifyContent: 'center' },
  plate: { ...typography.mono, fontSize: 18, color: colors.textPrimary },
  owner: { ...typography.body, color: colors.textSecondary, marginTop: 2 },
  row: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', marginTop: spacing.sm },
  time: { ...typography.caption, color: colors.textTertiary },
  confidence: { ...typography.caption, color: colors.textSecondary, marginTop: spacing.xs },
});
