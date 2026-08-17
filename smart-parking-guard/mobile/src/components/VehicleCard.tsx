import React from 'react';
import { View, Text, StyleSheet, Image, Pressable } from 'react-native';
import Icon from 'react-native-vector-icons/MaterialCommunityIcons';
import { colors, radius, spacing, typography, elevation } from '@theme/index';
import { StatusBadge } from './StatusBadge';

interface VehicleCardProps {
  plateNumber: string;
  subtitle?: string;
  timestamp?: string;
  authorized: boolean;
  imageUrl?: string;
  onPress: () => void;
}

export const VehicleCard: React.FC<VehicleCardProps> = ({
  plateNumber,
  subtitle,
  timestamp,
  authorized,
  imageUrl,
  onPress,
}) => {
  return (
    <Pressable onPress={onPress} style={({ pressed }) => [styles.card, pressed && styles.pressed]}>
      <View style={styles.imageWrap}>
        {imageUrl ? (
          <Image source={{ uri: imageUrl }} style={styles.image} resizeMode="cover" />
        ) : (
          <View style={styles.imagePlaceholder}>
            <Icon name="car" size={20} color={colors.textTertiary} />
          </View>
        )}
      </View>
      <View style={styles.content}>
        <Text style={styles.plate}>{plateNumber}</Text>
        {!!subtitle && <Text style={styles.subtitle} numberOfLines={1}>{subtitle}</Text>}
        {!!timestamp && <Text style={styles.timestamp}>{timestamp}</Text>}
      </View>
      <StatusBadge label={authorized ? 'Authorized' : 'Unauthorized'} tone={authorized ? 'success' : 'danger'} compact />
    </Pressable>
  );
};

const styles = StyleSheet.create({
  card: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: colors.surfaceCard,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: colors.border,
    padding: spacing.md,
    marginBottom: spacing.md,
    ...elevation.card,
  },
  pressed: { opacity: 0.85 },
  imageWrap: { width: 48, height: 48, borderRadius: radius.sm, overflow: 'hidden', marginRight: spacing.md },
  image: { width: '100%', height: '100%' },
  imagePlaceholder: {
    width: '100%', height: '100%', backgroundColor: colors.surfaceElevated,
    alignItems: 'center', justifyContent: 'center',
  },
  content: { flex: 1 },
  plate: { ...typography.mono, color: colors.textPrimary },
  subtitle: { ...typography.caption, color: colors.textSecondary, marginTop: 2 },
  timestamp: { ...typography.caption, color: colors.textTertiary, marginTop: 2 },
});
