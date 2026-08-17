import React from 'react';
import { View, Text, StyleSheet } from 'react-native';
import { colors, radius, spacing, typography } from '@theme/index';

interface ConfidenceBadgeProps {
  label: string;
  value: number; // 0..1
}

const getTone = (value: number) => {
  if (value >= 0.85) return colors.success;
  if (value >= 0.6) return colors.warning;
  return colors.danger;
};

export const ConfidenceBadge: React.FC<ConfidenceBadgeProps> = ({ label, value }) => {
  const pct = Math.round(value * 100);
  const tone = getTone(value);

  return (
    <View style={styles.container}>
      <Text style={styles.label}>{label}</Text>
      <View style={styles.row}>
        <View style={styles.track}>
          <View style={[styles.fill, { width: `${pct}%`, backgroundColor: tone }]} />
        </View>
        <Text style={[styles.value, { color: tone }]}>{pct}%</Text>
      </View>
    </View>
  );
};

const styles = StyleSheet.create({
  container: { minWidth: 120 },
  label: { ...typography.caption, color: colors.textTertiary, marginBottom: spacing.xs, textTransform: 'uppercase' },
  row: { flexDirection: 'row', alignItems: 'center' },
  track: {
    flex: 1,
    height: 6,
    borderRadius: radius.pill,
    backgroundColor: colors.surfaceElevated,
    overflow: 'hidden',
    marginRight: spacing.sm,
  },
  fill: { height: '100%', borderRadius: radius.pill },
  value: { ...typography.bodyStrong, minWidth: 40, textAlign: 'right' },
});
