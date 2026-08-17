import React from 'react';
import { View, Text, StyleSheet } from 'react-native';
import { colors, radius, spacing, typography } from '@theme/index';

export type BadgeTone = 'success' | 'danger' | 'warning' | 'info' | 'neutral';

interface StatusBadgeProps {
  label: string;
  tone: BadgeTone;
  dot?: boolean;
  compact?: boolean;
}

const toneStyles: Record<BadgeTone, { bg: string; fg: string; dot: string }> = {
  success: { bg: colors.successMuted, fg: colors.successText, dot: colors.success },
  danger: { bg: colors.dangerMuted, fg: colors.dangerText, dot: colors.danger },
  warning: { bg: colors.warningMuted, fg: colors.warningText, dot: colors.warning },
  info: { bg: colors.infoMuted, fg: colors.info, dot: colors.info },
  neutral: { bg: colors.surfaceElevated, fg: colors.textSecondary, dot: colors.textTertiary },
};

export const StatusBadge: React.FC<StatusBadgeProps> = ({ label, tone, dot = true, compact = false }) => {
  const t = toneStyles[tone];
  return (
    <View style={[styles.container, { backgroundColor: t.bg }, compact && styles.compact]}>
      {dot && <View style={[styles.dot, { backgroundColor: t.dot }]} />}
      <Text style={[styles.label, { color: t.fg }]} numberOfLines={1}>
        {label}
      </Text>
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: spacing.md,
    paddingVertical: spacing.xs + 2,
    borderRadius: radius.pill,
    alignSelf: 'flex-start',
  },
  compact: {
    paddingHorizontal: spacing.sm,
    paddingVertical: spacing.xs,
  },
  dot: {
    width: 7,
    height: 7,
    borderRadius: 4,
    marginRight: spacing.sm,
  },
  label: {
    ...typography.caption,
    textTransform: 'uppercase',
  },
});
