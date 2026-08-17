import React, { useState, useCallback } from 'react';
import { View, Text, StyleSheet, TextInput, ScrollView, Pressable, GestureResponderEvent, LayoutChangeEvent } from 'react-native';
import Svg, { Polygon, Circle } from 'react-native-svg';
import Icon from 'react-native-vector-icons/MaterialCommunityIcons';
import { ScreenContainer } from '@components/ScreenContainer';
import { PrimaryButton } from '@components/PrimaryButton';
import { colors, radius, spacing, typography, elevation } from '@theme/index';
import { parkingZoneApi } from '@api/parkingZoneApi';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { cameraApi } from '@api/cameraApi';
import { ZonePoint } from '@types/parkingZone';
import { ApiError } from '@api/axiosClient';

/**
 * Zone boundary editor. The camera frame is treated as the drawing canvas;
 * taps append polygon vertices in normalized (0..1) coordinates so the
 * backend AI pipeline can map them onto the source frame resolution.
 */
export const ParkingZoneScreen: React.FC = () => {
  const queryClient = useQueryClient();
  const [zoneName, setZoneName] = useState('');
  const [points, setPoints] = useState<ZonePoint[]>([]);
  const [canvasSize, setCanvasSize] = useState({ width: 0, height: 0 });
  const [submitError, setSubmitError] = useState<string | null>(null);

  const { data: cameras } = useQuery({ queryKey: ['cameras'], queryFn: cameraApi.getStatus });
  const activeCamera = cameras?.[0];

  const saveZone = useMutation({
    mutationFn: () =>
      parkingZoneApi.create({
        name: zoneName.trim(),
        cameraId: activeCamera?.id ?? '',
        polygon: points,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['parking-zones'] });
      setPoints([]);
      setZoneName('');
    },
    onError: (err: unknown) => setSubmitError((err as ApiError).message ?? 'Unable to save zone.'),
  });

  const onCanvasLayout = useCallback((e: LayoutChangeEvent) => {
    const { width, height } = e.nativeEvent.layout;
    setCanvasSize({ width, height });
  }, []);

  const onCanvasPress = (e: GestureResponderEvent) => {
    if (canvasSize.width === 0) return;
    const { locationX, locationY } = e.nativeEvent;
    setPoints(prev => [...prev, { x: locationX / canvasSize.width, y: locationY / canvasSize.height }]);
  };

  const undoLast = () => setPoints(prev => prev.slice(0, -1));
  const clearAll = () => setPoints([]);

  const canSave = zoneName.trim().length > 0 && points.length >= 3 && !!activeCamera;

  return (
    <ScreenContainer edges={['left', 'right']}>
      <ScrollView contentContainerStyle={styles.scroll} keyboardShouldPersistTaps="handled">
        <View style={styles.introRow}>
          <Icon name="vector-polygon" size={18} color={colors.primaryText} />
          <Text style={styles.introText}>
            Tap on the camera view to place boundary points for a reserved parking area.
          </Text>
        </View>

        <View style={styles.canvasWrap} onLayout={onCanvasLayout}>
          <Pressable style={StyleSheet.absoluteFill} onPress={onCanvasPress}>
            <View style={styles.cameraLabel}>
              <Icon name="cctv" size={13} color={colors.textSecondary} />
              <Text style={styles.cameraLabelText}>{activeCamera?.name ?? 'Main Parking Camera'}</Text>
            </View>

            {canvasSize.width > 0 && (
              <Svg width={canvasSize.width} height={canvasSize.height} style={StyleSheet.absoluteFill}>
                {points.length >= 2 && (
                  <Polygon
                    points={points.map(p => `${p.x * canvasSize.width},${p.y * canvasSize.height}`).join(' ')}
                    fill={colors.boxZoneFill}
                    stroke={colors.boxZone}
                    strokeWidth={2}
                  />
                )}
                {points.map((p, i) => (
                  <Circle
                    key={i}
                    cx={p.x * canvasSize.width}
                    cy={p.y * canvasSize.height}
                    r={5}
                    fill={colors.danger}
                    stroke="#fff"
                    strokeWidth={1.5}
                  />
                ))}
              </Svg>
            )}

            {points.length === 0 && (
              <View style={styles.hintOverlay}>
                <Icon name="gesture-tap" size={24} color={colors.textTertiary} />
                <Text style={styles.hintText}>Tap to start drawing the reserved zone</Text>
              </View>
            )}
          </Pressable>
        </View>

        <View style={styles.pointActions}>
          <Text style={styles.pointCount}>{points.length} point{points.length !== 1 ? 's' : ''} placed</Text>
          <View style={{ flexDirection: 'row', gap: spacing.sm }}>
            <Pressable style={styles.smallButton} onPress={undoLast} disabled={points.length === 0}>
              <Text style={styles.smallButtonText}>Undo</Text>
            </Pressable>
            <Pressable style={styles.smallButton} onPress={clearAll} disabled={points.length === 0}>
              <Text style={styles.smallButtonText}>Clear</Text>
            </Pressable>
          </View>
        </View>

        <Text style={styles.label}>ZONE NAME</Text>
        <TextInput
          style={styles.input}
          value={zoneName}
          onChangeText={setZoneName}
          placeholder="Executive Parking"
          placeholderTextColor={colors.textTertiary}
        />

        <Text style={styles.label}>CAMERA</Text>
        <View style={styles.cameraChip}>
          <Icon name="cctv" size={16} color={colors.textSecondary} />
          <Text style={styles.cameraChipText}>{activeCamera?.name ?? 'No camera connected'}</Text>
        </View>

        {!!submitError && (
          <View style={styles.errorBox}>
            <Icon name="alert-circle-outline" size={16} color={colors.dangerText} />
            <Text style={styles.errorText}>{submitError}</Text>
          </View>
        )}

        <PrimaryButton
          label="SAVE ZONE"
          onPress={() => saveZone.mutate()}
          disabled={!canSave}
          loading={saveZone.isPending}
          style={{ marginTop: spacing.xl }}
        />
      </ScrollView>
    </ScreenContainer>
  );
};

const styles = StyleSheet.create({
  scroll: { padding: spacing.lg, paddingBottom: spacing.xxxl },
  introRow: { flexDirection: 'row', alignItems: 'flex-start', marginBottom: spacing.lg },
  introText: { ...typography.body, color: colors.textSecondary, marginLeft: spacing.sm, flex: 1 },
  canvasWrap: {
    width: '100%', aspectRatio: 16 / 9, borderRadius: radius.lg, overflow: 'hidden',
    backgroundColor: colors.surfaceCard, borderWidth: 1, borderColor: colors.border, ...elevation.card,
  },
  cameraLabel: {
    position: 'absolute', top: spacing.md, left: spacing.md, flexDirection: 'row', alignItems: 'center',
    backgroundColor: colors.overlay, paddingHorizontal: spacing.md, paddingVertical: spacing.xs,
    borderRadius: radius.pill, zIndex: 2,
  },
  cameraLabelText: { ...typography.caption, color: '#fff', marginLeft: spacing.xs },
  hintOverlay: { flex: 1, alignItems: 'center', justifyContent: 'center' },
  hintText: { ...typography.caption, color: colors.textTertiary, marginTop: spacing.sm },
  pointActions: {
    flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center',
    marginTop: spacing.md, marginBottom: spacing.xl,
  },
  pointCount: { ...typography.caption, color: colors.textTertiary },
  smallButton: {
    paddingHorizontal: spacing.md, paddingVertical: spacing.xs, borderRadius: radius.sm,
    backgroundColor: colors.surfaceCard, borderWidth: 1, borderColor: colors.border,
  },
  smallButtonText: { ...typography.caption, color: colors.textSecondary },
  label: { ...typography.overline, color: colors.textTertiary, marginBottom: spacing.sm },
  input: {
    backgroundColor: colors.surfaceCard, borderRadius: radius.md, borderWidth: 1, borderColor: colors.border,
    paddingHorizontal: spacing.lg, height: 50, ...typography.body, color: colors.textPrimary, marginBottom: spacing.lg,
  },
  cameraChip: {
    flexDirection: 'row', alignItems: 'center', backgroundColor: colors.surfaceCard,
    borderRadius: radius.md, borderWidth: 1, borderColor: colors.border, padding: spacing.md,
  },
  cameraChipText: { ...typography.body, color: colors.textPrimary, marginLeft: spacing.sm },
  errorBox: {
    flexDirection: 'row', alignItems: 'center', backgroundColor: colors.dangerMuted,
    borderRadius: radius.md, padding: spacing.md, marginTop: spacing.lg,
  },
  errorText: { ...typography.caption, color: colors.dangerText, marginLeft: spacing.sm, flex: 1 },
});
