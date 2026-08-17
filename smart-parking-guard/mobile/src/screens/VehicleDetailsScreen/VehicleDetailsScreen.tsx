import React, { useEffect } from 'react';
import { View, Text, StyleSheet, ScrollView, Image, Pressable, Alert } from 'react-native';
import { useRoute, RouteProp, useNavigation } from '@react-navigation/native';
import { NativeStackNavigationProp } from '@react-navigation/native-stack';
import Icon from 'react-native-vector-icons/MaterialCommunityIcons';
import { ScreenContainer } from '@components/ScreenContainer';
import { StatusBadge } from '@components/StatusBadge';
import { PrimaryButton } from '@components/PrimaryButton';
import { LoadingState } from '@components/LoadingState';
import { ErrorState } from '@components/ErrorState';
import { EmptyState } from '@components/EmptyState';
import { colors, radius, spacing, typography, elevation } from '@theme/index';
import { useVehicle, useVehicleHistory, useVehicleMutations } from '@hooks/useVehicles';
import { formatDateTime } from '@utils/dateUtils';
import { RootStackParamList } from '@navigation/types';
import { ApiError } from '@api/axiosClient';

type Route = RouteProp<RootStackParamList, 'VehicleDetails'>;
type Nav = NativeStackNavigationProp<RootStackParamList>;

export const VehicleDetailsScreen: React.FC = () => {
  const { params } = useRoute<Route>();
  const navigation = useNavigation<Nav>();
  const { data: vehicle, isLoading, isError, refetch } = useVehicle(params.vehicleId);
  const { data: history } = useVehicleHistory(params.vehicleId);
  const { authorize, deauthorize, remove } = useVehicleMutations();

  useEffect(() => {
    navigation.setOptions({ headerTitle: vehicle?.plateNumber ?? 'Vehicle Details' });
  }, [navigation, vehicle?.plateNumber]);

  if (isLoading) {
    return (
      <ScreenContainer edges={['left', 'right']}>
        <LoadingState label="Loading vehicle…" />
      </ScreenContainer>
    );
  }

  if (isError || !vehicle) {
    return (
      <ScreenContainer edges={['left', 'right']}>
        <ErrorState message="Unable to load vehicle details." onRetry={refetch} />
      </ScreenContainer>
    );
  }

  const toggling = authorize.isPending || deauthorize.isPending;

  const onToggleAuth = () => {
    const action = vehicle.authorized ? deauthorize : authorize;
    const label = vehicle.authorized ? 'deauthorize' : 'authorize';
    Alert.alert(
      vehicle.authorized ? 'Revoke Access' : 'Grant Access',
      `${vehicle.authorized ? 'Deauthorize' : 'Authorize'} ${vehicle.plateNumber} for reserved parking?`,
      [
        { text: 'Cancel', style: 'cancel' },
        {
          text: label.charAt(0).toUpperCase() + label.slice(1),
          style: vehicle.authorized ? 'destructive' : 'default',
          onPress: () =>
            action.mutate(vehicle.id, {
              onError: (err: unknown) =>
                Alert.alert('Update failed', (err as ApiError).message ?? 'Please try again.'),
            }),
        },
      ],
    );
  };

  const onDelete = () => {
    Alert.alert(
      'Delete Vehicle',
      `Permanently remove ${vehicle.plateNumber} from the registry?`,
      [
        { text: 'Cancel', style: 'cancel' },
        {
          text: 'Delete',
          style: 'destructive',
          onPress: () =>
            remove.mutate(vehicle.id, {
              onSuccess: () => navigation.goBack(),
              onError: (err: unknown) =>
                Alert.alert('Delete failed', (err as ApiError).message ?? 'Please try again.'),
            }),
        },
      ],
    );
  };

  return (
    <ScreenContainer edges={['left', 'right']}>
      <ScrollView contentContainerStyle={styles.scroll}>
        <View style={styles.headerCard}>
          <View style={styles.imageWrap}>
            {vehicle.imageUrl ? (
              <Image source={{ uri: vehicle.imageUrl }} style={styles.image} resizeMode="cover" />
            ) : (
              <Icon name="car" size={26} color={colors.textTertiary} />
            )}
          </View>
          <Text style={styles.plate}>{vehicle.plateNumber}</Text>
          <StatusBadge
            label={vehicle.authorized ? 'Authorized' : 'Unauthorized'}
            tone={vehicle.authorized ? 'success' : 'danger'}
          />
        </View>

        <View style={styles.card}>
          <InfoRow label="Owner" value={vehicle.ownerName} />
          <InfoRow label="Employee ID" value={vehicle.employeeId || '—'} />
          <InfoRow label="Department" value={vehicle.department || '—'} />
          <InfoRow label="Vehicle Type" value={vehicle.vehicleType} last />
        </View>

        <View style={styles.actions}>
          <PrimaryButton
            label={vehicle.authorized ? 'DEAUTHORIZE' : 'AUTHORIZE'}
            variant={vehicle.authorized ? 'outline' : 'primary'}
            loading={toggling}
            onPress={onToggleAuth}
            style={{ flex: 1, marginRight: spacing.md }}
          />
          <PrimaryButton
            label="EDIT"
            variant="outline"
            onPress={() => navigation.navigate('VehicleRegistration', { vehicleId: vehicle.id })}
            style={{ flex: 1 }}
          />
        </View>

        <Pressable style={styles.deleteButton} onPress={onDelete} disabled={remove.isPending}>
          <Icon name="trash-can-outline" size={16} color={colors.dangerText} />
          <Text style={styles.deleteButtonText}>
            {remove.isPending ? 'Deleting…' : 'Delete Vehicle'}
          </Text>
        </Pressable>

        <Text style={styles.sectionTitle}>Detection History</Text>
        {!history || history.length === 0 ? (
          <EmptyState
            icon="history"
            title="No detection history"
            subtitle="This vehicle hasn't been detected by any camera yet."
          />
        ) : (
          <View style={styles.historyList}>
            {history.map(item => (
              <View key={item.id} style={styles.historyItem}>
                <View
                  style={[
                    styles.historyDot,
                    { backgroundColor: item.authorized ? colors.success : colors.danger },
                  ]}
                />
                <View style={{ flex: 1 }}>
                  <View style={styles.historyRow}>
                    <StatusBadge
                      label={item.authorized ? 'Authorized' : 'Unauthorized'}
                      tone={item.authorized ? 'success' : 'danger'}
                      compact
                    />
                    <Text style={styles.historyTime}>{formatDateTime(item.timestamp)}</Text>
                  </View>
                  <Text style={styles.historyZone}>{item.zone}</Text>
                  <Text style={styles.historyConfidence}>
                    {Math.round(item.confidence * 100)}% confidence
                  </Text>
                </View>
              </View>
            ))}
          </View>
        )}
      </ScrollView>
    </ScreenContainer>
  );
};

const InfoRow: React.FC<{ label: string; value: string; last?: boolean }> = ({ label, value, last }) => (
  <View style={[styles.infoRow, !last && styles.infoRowBorder]}>
    <Text style={styles.infoLabel}>{label}</Text>
    <Text style={styles.infoValue}>{value}</Text>
  </View>
);

const styles = StyleSheet.create({
  scroll: { padding: spacing.lg, paddingBottom: spacing.xxxl },
  headerCard: { alignItems: 'center', marginBottom: spacing.lg },
  imageWrap: {
    width: 72, height: 72, borderRadius: radius.lg, backgroundColor: colors.surfaceCard,
    borderWidth: 1, borderColor: colors.border, alignItems: 'center', justifyContent: 'center',
    overflow: 'hidden', marginBottom: spacing.md,
  },
  image: { width: '100%', height: '100%' },
  plate: { ...typography.mono, fontSize: 22, color: colors.textPrimary, marginBottom: spacing.sm },
  card: {
    backgroundColor: colors.surfaceCard, borderRadius: radius.lg, borderWidth: 1, borderColor: colors.border,
    paddingHorizontal: spacing.lg, ...elevation.card,
  },
  infoRow: { flexDirection: 'row', justifyContent: 'space-between', paddingVertical: spacing.md },
  infoRowBorder: { borderBottomWidth: 1, borderBottomColor: colors.divider },
  infoLabel: { ...typography.body, color: colors.textTertiary },
  infoValue: { ...typography.bodyStrong, color: colors.textPrimary, textTransform: 'capitalize' },
  actions: { flexDirection: 'row', marginTop: spacing.lg },
  deleteButton: {
    flexDirection: 'row', alignItems: 'center', justifyContent: 'center',
    marginTop: spacing.md, paddingVertical: spacing.md,
  },
  deleteButtonText: { ...typography.bodyStrong, color: colors.dangerText, marginLeft: spacing.xs },
  sectionTitle: { ...typography.title, color: colors.textPrimary, marginTop: spacing.xxl, marginBottom: spacing.md },
  historyList: {
    backgroundColor: colors.surfaceCard, borderRadius: radius.lg, borderWidth: 1, borderColor: colors.border,
    padding: spacing.lg,
  },
  historyItem: { flexDirection: 'row', marginBottom: spacing.lg },
  historyDot: { width: 8, height: 8, borderRadius: 4, marginTop: 6, marginRight: spacing.md },
  historyRow: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  historyTime: { ...typography.caption, color: colors.textTertiary },
  historyZone: { ...typography.body, color: colors.textSecondary, marginTop: 2 },
  historyConfidence: { ...typography.caption, color: colors.textTertiary, marginTop: 2 },
});
