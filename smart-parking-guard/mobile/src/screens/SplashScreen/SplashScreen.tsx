import React from 'react';
import { View, Text, StyleSheet } from 'react-native';
import Icon from 'react-native-vector-icons/MaterialCommunityIcons';
import { colors, spacing, typography } from '@theme/index';

export const SplashScreen: React.FC = () => {
  return (
    <View style={styles.container}>
      <View style={styles.badge}>
        <Icon name="shield-car" size={44} color={colors.primary} />
      </View>
      <Text style={styles.title}>Smart Parking Guard</Text>
      <Text style={styles.subtitle}>AI-POWERED PARKING SECURITY</Text>
      <View style={styles.footer}>
        <View style={styles.dot} />
        <Text style={styles.footerText}>Initializing secure session…</Text>
      </View>
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: colors.background,
    alignItems: 'center',
    justifyContent: 'center',
    padding: spacing.xxl,
  },
  badge: {
    width: 88,
    height: 88,
    borderRadius: 24,
    backgroundColor: colors.primaryMuted,
    alignItems: 'center',
    justifyContent: 'center',
    marginBottom: spacing.xl,
  },
  title: { ...typography.headline, color: colors.textPrimary, textAlign: 'center' },
  subtitle: {
    ...typography.overline,
    color: colors.primaryText,
    marginTop: spacing.sm,
    textAlign: 'center',
  },
  footer: {
    position: 'absolute',
    bottom: spacing.xxxl * 2,
    flexDirection: 'row',
    alignItems: 'center',
  },
  dot: {
    width: 6,
    height: 6,
    borderRadius: 3,
    backgroundColor: colors.success,
    marginRight: spacing.sm,
  },
  footerText: { ...typography.caption, color: colors.textTertiary },
});
