import React from 'react';
import { View, Text, StyleSheet } from 'react-native';
import Icon from 'react-native-vector-icons/MaterialCommunityIcons';
import { colors, spacing, typography } from '@theme/index';

interface EmptyStateProps {
  icon?: string;
  title: string;
  subtitle?: string;
}

export const EmptyState: React.FC<EmptyStateProps> = ({ icon = 'shield-check-outline', title, subtitle }) => (
  <View style={styles.container}>
    <View style={styles.iconWrap}>
      <Icon name={icon} size={30} color={colors.textTertiary} />
    </View>
    <Text style={styles.title}>{title}</Text>
    {!!subtitle && <Text style={styles.subtitle}>{subtitle}</Text>}
  </View>
);

const styles = StyleSheet.create({
  container: { flex: 1, alignItems: 'center', justifyContent: 'center', padding: spacing.xxxl },
  iconWrap: {
    width: 64, height: 64, borderRadius: 32, backgroundColor: colors.surfaceElevated,
    alignItems: 'center', justifyContent: 'center', marginBottom: spacing.lg,
  },
  title: { ...typography.titleSmall, color: colors.textPrimary, textAlign: 'center' },
  subtitle: { ...typography.body, color: colors.textTertiary, textAlign: 'center', marginTop: spacing.xs },
});
