import React from 'react';
import { View, Text, StyleSheet } from 'react-native';
import Icon from 'react-native-vector-icons/MaterialCommunityIcons';
import { colors, radius, spacing, typography, elevation } from '@theme/index';

interface StatCardProps {
  value: string | number;
  label: string;
  icon: string;
  tone?: 'default' | 'success' | 'danger' | 'warning';
}

const toneColor: Record<NonNullable<StatCardProps['tone']>, string> = {
  default: colors.primaryText,
  success: colors.successText,
  danger: colors.dangerText,
  warning: colors.warningText,
};

export const StatCard: React.FC<StatCardProps> = ({ value, label, icon, tone = 'default' }) => {
  const accent = toneColor[tone];
  return (
    <View style={styles.card}>
      <View style={[styles.iconWrap, { backgroundColor: `${accent}1A` }]}>
        <Icon name={icon} size={18} color={accent} />
      </View>
      <Text style={styles.value}>{value}</Text>
      <Text style={styles.label}>{label}</Text>
    </View>
  );
};

const styles = StyleSheet.create({
  card: {
    flex: 1,
    backgroundColor: colors.surfaceCard,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: colors.border,
    padding: spacing.lg,
    minWidth: 140,
    ...elevation.card,
  },
  iconWrap: {
    width: 32,
    height: 32,
    borderRadius: radius.sm,
    alignItems: 'center',
    justifyContent: 'center',
    marginBottom: spacing.md,
  },
  value: { ...typography.statNumber, color: colors.textPrimary },
  label: { ...typography.caption, color: colors.textSecondary, marginTop: spacing.xs },
});
