import React from 'react';
import { View, Text, StyleSheet, Image, ScrollView } from 'react-native';
import { useRoute, RouteProp, useNavigation } from '@react-navigation/native';
import { NativeStackNavigationProp } from '@react-navigation/native-stack';
import Icon from 'react-native-vector-icons/MaterialCommunityIcons';
import { useQuery } from '@tanstack/react-query';
import { ScreenContainer } from '@components/ScreenContainer';
import { StatusBadge } from '@components/StatusBadge';
import { ConfidenceBadge } from '@components/ConfidenceBadge';
import { PrimaryButton } from '@components/PrimaryButton';
import { LoadingState } from '@components/LoadingState';
import { ErrorState } from '@components/ErrorState';
import { colors, radius, spacing, typography, elevation } from '@theme/index';
import { alertApi } from '@api/alertApi';
import { useAlerts } from '@hooks/useAlerts';
import { formatFullDateTime } from '@utils/dateUtils';
import { RootStackParamList } from '@navigation/types';

type Route = RouteProp<RootStackParamList, 'AlertDetails'>;
type Nav = NativeStackNavigationProp<RootStackParamList>;

export const AlertDetailsScreen: React.FC = () => {
  const { params } = useRoute<Route>();
  const navigation = useNavigation<Nav>();
  const { acknowledge, resolve } = useAlerts();

  const { data: alert, isLoading, isError, refetch } = useQuery({
    queryKey: ['alert', params.alertId],
    queryFn: () => alertApi.getById(params.alertId),
  });

  if (isLoading) {
    return (
      <ScreenContainer edges={['left', 'right']}>
        <LoadingState label="Loading evidence…" />
      </ScreenContainer>
    );
  }

  if (isError || !alert) {
    return (
      <ScreenContainer edges={['left', 'right']}>
        <ErrorState message="Unable to load alert evidence." onRetry={refetch} />
      </ScreenContainer>
    );
  }

  const statusMeta =
    alert.status === 'active'
      ? { label: 'UNAUTHORIZED VEHICLE', tone: 'danger' as const }
      : alert.status === 'acknowledged'
      ? { label: 'ACKNOWLEDGED', tone: 'warning' as const }
      : { label: 'RESOLVED', tone: 'success' as const };

  return (
    <ScreenContainer edges={['left', 'right']}>
      <ScrollView contentContainerStyle={styles.scroll}>
        <View style={styles.titleRow}>
          <Icon
            name={alert.status === 'active' ? 'alert-decagram' : 'shield-check-outline'}
            size={20}
            color={alert.status === 'active' ? colors.dangerText : colors.successText}
          />
          <Text style={[styles.title, { color: alert.status === 'active' ? colors.dangerText : colors.textPrimary }]}>
            {statusMeta.label}
          </Text>
        </View>

        <View style={styles.imageWrap}>
          {alert.imageUrl ? (
            <Image source={{ uri: alert.imageUrl }} style={styles.image} resizeMode="cover" />
          ) : (
            <View style={styles.imagePlaceholder}>
              <Icon name="car" size={30} color={colors.textTertiary} />
              <Text style={styles.imagePlaceholderText}>Vehicle image unavailable</Text>
            </View>
          )}
        </View>

        {alert.plateImageUrl && (
          <View style={styles.plateImageWrap}>
            <Image source={{ uri: alert.plateImageUrl }} style={styles.plateImage} resizeMode="cover" />
            <View style={styles.plateImageBadge}>
              <Text style={styles.plateImageBadgeText}>LICENSE PLATE CROP</Text>
            </View>
          </View>
        )}

        <View style={styles.card}>
          <View style={styles.fieldRow}>
            <View style={styles.field}>
              <Text style={styles.fieldLabel}>Plate</Text>
              <Text style={styles.fieldValuePlate}>{alert.plateNumber}</Text>
            </View>
            <View style={styles.field}>
              <Text style={styles.fieldLabel}>Status</Text>
              <StatusBadge label={statusMeta.label} tone={statusMeta.tone} compact />
            </View>
          </View>

          <View style={styles.fieldRow}>
            <View style={styles.field}>
              <Text style={styles.fieldLabel}>Zone</Text>
              <Text style={styles.fieldValue}>{alert.zone}</Text>
            </View>
            <View style={styles.field}>
              <Text style={styles.fieldLabel}>Camera</Text>
              <Text style={styles.fieldValue}>{alert.cameraName}</Text>
            </View>
          </View>

          <View style={styles.fieldRow}>
            <View style={styles.field}>
              <Text style={styles.fieldLabel}>First Detected</Text>
              <Text style={styles.fieldValue}>{formatFullDateTime(alert.detectedAt)}</Text>
            </View>
            <View style={styles.field}>
              <Text style={styles.fieldLabel}>Last Seen</Text>
              <Text style={styles.fieldValue}>
                {formatFullDateTime(alert.lastSeenAt || alert.detectedAt)}
              </Text>
            </View>
          </View>

          <View style={styles.fieldRow}>
            <View style={styles.field}>
              <Text style={styles.fieldLabel}>Sightings</Text>
              <Text style={styles.fieldValue}>{alert.sightingCount ?? 1}</Text>
            </View>
            <View style={styles.field}>
              <Text style={styles.fieldLabel}>Violations Today</Text>
              <Text style={styles.fieldValue}>{alert.violationsToday}</Text>
            </View>
          </View>

          {alert.resolvedAt && (
            <View style={styles.fieldRow}>
              <View style={styles.field}>
                <Text style={styles.fieldLabel}>Resolved</Text>
                <Text style={styles.fieldValue}>{formatFullDateTime(alert.resolvedAt)}</Text>
              </View>
            </View>
          )}

          <View style={styles.confidenceRow}>
            <ConfidenceBadge label="Vehicle Confidence" value={alert.vehicleConfidence} />
            <ConfidenceBadge label="OCR Confidence" value={alert.ocrConfidence} />
          </View>
        </View>

        {alert.status !== 'resolved' && (
          <View style={styles.actions}>
            {alert.status === 'active' && (
              <PrimaryButton
                label="ACKNOWLEDGE"
                variant="outline"
                loading={acknowledge.isPending}
                onPress={() =>
                  acknowledge.mutate(alert.id, {
                    onSuccess: () => refetch(),
                  })
                }
                style={{ flex: 1, marginRight: spacing.md }}
              />
            )}
            <PrimaryButton
              label="RESOLVE"
              loading={resolve.isPending}
              onPress={() =>
                resolve.mutate(alert.id, {
                  onSuccess: () => navigation.goBack(),
                })
              }
              style={{ flex: 1 }}
            />
          </View>
        )}
      </ScrollView>
    </ScreenContainer>
  );
};

const styles = StyleSheet.create({
  scroll: { padding: spacing.lg, paddingBottom: spacing.xxxl },
  titleRow: { flexDirection: 'row', alignItems: 'center', marginBottom: spacing.lg },
  title: { ...typography.title, marginLeft: spacing.sm, letterSpacing: 0.3 },
  imageWrap: {
    width: '100%', aspectRatio: 16 / 10, borderRadius: radius.lg, overflow: 'hidden',
    backgroundColor: colors.surfaceCard, borderWidth: 1, borderColor: colors.border, ...elevation.card,
  },
  image: { width: '100%', height: '100%' },
  imagePlaceholder: { flex: 1, alignItems: 'center', justifyContent: 'center' },
  imagePlaceholderText: { ...typography.caption, color: colors.textTertiary, marginTop: spacing.sm },
  plateImageWrap: {
    marginTop: spacing.md, width: '60%', aspectRatio: 3, borderRadius: radius.md, overflow: 'hidden',
    borderWidth: 1, borderColor: colors.border,
  },
  plateImage: { width: '100%', height: '100%' },
  plateImageBadge: {
    position: 'absolute', bottom: 0, left: 0, right: 0, backgroundColor: colors.overlay,
    paddingVertical: 4, alignItems: 'center',
  },
  plateImageBadgeText: { ...typography.overline, color: '#fff', fontSize: 9 },
  card: {
    marginTop: spacing.lg, backgroundColor: colors.surfaceCard, borderRadius: radius.lg,
    borderWidth: 1, borderColor: colors.border, padding: spacing.lg, ...elevation.card,
  },
  fieldRow: { flexDirection: 'row', marginBottom: spacing.lg },
  field: { flex: 1 },
  fieldLabel: { ...typography.caption, color: colors.textTertiary, marginBottom: 4 },
  fieldValue: { ...typography.bodyStrong, color: colors.textPrimary },
  fieldValuePlate: { ...typography.mono, fontSize: 18, color: colors.textPrimary },
  confidenceRow: { flexDirection: 'row', gap: spacing.lg, marginTop: spacing.xs },
  actions: { flexDirection: 'row', marginTop: spacing.xl },
});
