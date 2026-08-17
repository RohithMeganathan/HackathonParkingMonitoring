import React, { useEffect, useRef, useState } from 'react';
import { View, Text, StyleSheet, Pressable, Animated } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import Icon from 'react-native-vector-icons/MaterialCommunityIcons';
import { colors, radius, spacing, typography, elevation } from '@theme/index';
import { notificationService } from '@services/notificationService';
import { navigate } from '@navigation/navigationRef';

/**
 * Foreground security banner for unauthorized-vehicle alerts.
 * Tap opens Alert Details when an alertId is present.
 */
export const AlertBanner: React.FC = () => {
  const insets = useSafeAreaInsets();
  const [visible, setVisible] = useState(false);
  const [title, setTitle] = useState('');
  const [message, setMessage] = useState('');
  const [alertId, setAlertId] = useState<string | undefined>();
  const opacity = useRef(new Animated.Value(0)).current;
  const hideTimer = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    return notificationService.subscribe(payload => {
      setTitle(payload.title);
      setMessage(payload.message);
      setAlertId(payload.alertId);
      setVisible(true);
      Animated.timing(opacity, { toValue: 1, duration: 180, useNativeDriver: true }).start();

      if (hideTimer.current) clearTimeout(hideTimer.current);
      hideTimer.current = setTimeout(() => {
        Animated.timing(opacity, { toValue: 0, duration: 220, useNativeDriver: true }).start(
          () => setVisible(false),
        );
      }, 6500);
    });
  }, [opacity]);

  if (!visible) return null;

  const onPress = () => {
    if (alertId) {
      navigate('AlertDetails', { alertId });
    }
    setVisible(false);
  };

  return (
    <Animated.View
      pointerEvents="box-none"
      style={[styles.wrap, { top: insets.top + spacing.sm, opacity }]}
    >
      <Pressable onPress={onPress} style={styles.banner}>
        <View style={styles.iconWrap}>
          <Icon name="alert-decagram" size={22} color={colors.dangerText} />
        </View>
        <View style={{ flex: 1 }}>
          <Text style={styles.title}>{title || 'UNAUTHORIZED VEHICLE'}</Text>
          <Text style={styles.message} numberOfLines={2}>
            {message}
          </Text>
        </View>
        <Icon name="chevron-right" size={20} color={colors.dangerText} />
      </Pressable>
    </Animated.View>
  );
};

const styles = StyleSheet.create({
  wrap: {
    position: 'absolute',
    left: spacing.md,
    right: spacing.md,
    zIndex: 1000,
  },
  banner: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: colors.dangerMuted,
    borderColor: colors.danger + '88',
    borderWidth: 1,
    borderRadius: radius.lg,
    padding: spacing.md,
    ...elevation.card,
  },
  iconWrap: {
    width: 36,
    height: 36,
    borderRadius: 18,
    backgroundColor: colors.surfaceCard,
    alignItems: 'center',
    justifyContent: 'center',
    marginRight: spacing.md,
  },
  title: { ...typography.overline, color: colors.dangerText },
  message: { ...typography.body, color: colors.textPrimary, marginTop: 2 },
});
