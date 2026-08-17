import React, { useMemo, useState } from 'react';
import { View, Text, StyleSheet, FlatList, Pressable, RefreshControl } from 'react-native';
import { useNavigation } from '@react-navigation/native';
import { NativeStackNavigationProp } from '@react-navigation/native-stack';
import Icon from 'react-native-vector-icons/MaterialCommunityIcons';
import { ScreenContainer } from '@components/ScreenContainer';
import { AlertCard } from '@components/AlertCard';
import { LoadingState } from '@components/LoadingState';
import { ErrorState } from '@components/ErrorState';
import { EmptyState } from '@components/EmptyState';
import { colors, radius, spacing, typography } from '@theme/index';
import { useAlerts } from '@hooks/useAlerts';
import { AlertItem, AlertStatus } from '@types/alert';
import { RootStackParamList } from '@navigation/types';

type Nav = NativeStackNavigationProp<RootStackParamList>;
type FilterKey = 'all' | AlertStatus;

const filters: { key: FilterKey; label: string }[] = [
  { key: 'all', label: 'All' },
  { key: 'active', label: 'Active' },
  { key: 'acknowledged', label: 'Acked' },
  { key: 'resolved', label: 'Resolved' },
];

export const AlertsScreen: React.FC = () => {
  const navigation = useNavigation<Nav>();
  const [filter, setFilter] = useState<FilterKey>('all');
  const {
    allAlerts,
    activeAlerts,
    isLoading,
    isError,
    refetch,
    isRefetching,
  } = useAlerts();

  const filtered = useMemo(() => {
    if (filter === 'all') return allAlerts;
    return allAlerts.filter(a => a.status === filter);
  }, [allAlerts, filter]);

  const uniqueActiveVehicles = useMemo(
    () => new Set(activeAlerts.map(a => a.plateNumber)).size,
    [activeAlerts],
  );

  if (isLoading) {
    return (
      <ScreenContainer>
        <LoadingState label="Loading alerts…" />
      </ScreenContainer>
    );
  }

  if (isError) {
    return (
      <ScreenContainer>
        <ErrorState message="Unable to load alerts." onRetry={refetch} />
      </ScreenContainer>
    );
  }

  return (
    <ScreenContainer>
      <View style={styles.header}>
        <Text style={styles.eyebrow}>SECURITY ALERTS</Text>
        <Text style={styles.title}>Alerts</Text>
        {uniqueActiveVehicles > 0 && (
          <View style={styles.activeBanner}>
            <Icon name="alert-decagram" size={16} color={colors.dangerText} />
            <Text style={styles.activeBannerText}>
              {uniqueActiveVehicles} unauthorized vehicle
              {uniqueActiveVehicles === 1 ? '' : 's'} need attention
            </Text>
          </View>
        )}

        <View style={styles.filterRow}>
          {filters.map(f => (
            <Pressable
              key={f.key}
              onPress={() => setFilter(f.key)}
              style={[styles.filterChip, filter === f.key && styles.filterChipActive]}
            >
              <Text style={[styles.filterChipText, filter === f.key && styles.filterChipTextActive]}>
                {f.label}
              </Text>
            </Pressable>
          ))}
        </View>
      </View>

      {filtered.length === 0 ? (
        <EmptyState
          icon="shield-check-outline"
          title="No alerts"
          subtitle="Unauthorized vehicle events will appear here as they're detected."
        />
      ) : (
        <FlatList
          data={filtered}
          keyExtractor={(item: AlertItem) => item.id}
          contentContainerStyle={styles.list}
          renderItem={({ item }) => (
            <AlertCard
              alert={item}
              onPress={() => navigation.navigate('AlertDetails', { alertId: item.id })}
            />
          )}
          refreshControl={
            <RefreshControl refreshing={isRefetching} onRefresh={refetch} tintColor={colors.primary} />
          }
        />
      )}
    </ScreenContainer>
  );
};

const styles = StyleSheet.create({
  header: { paddingHorizontal: spacing.lg, paddingTop: spacing.lg, paddingBottom: spacing.sm },
  eyebrow: { ...typography.overline, color: colors.primaryText },
  title: { ...typography.headline, color: colors.textPrimary, marginTop: 2 },
  activeBanner: {
    marginTop: spacing.md,
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: colors.dangerMuted,
    borderRadius: radius.md,
    borderWidth: 1,
    borderColor: colors.danger + '55',
    paddingHorizontal: spacing.md,
    paddingVertical: spacing.sm,
  },
  activeBannerText: { ...typography.caption, color: colors.dangerText, marginLeft: spacing.sm, flex: 1 },
  filterRow: { flexDirection: 'row', marginTop: spacing.md, gap: spacing.sm, flexWrap: 'wrap' },
  filterChip: {
    paddingHorizontal: spacing.md,
    paddingVertical: spacing.xs + 2,
    borderRadius: radius.pill,
    backgroundColor: colors.surfaceCard,
    borderWidth: 1,
    borderColor: colors.border,
  },
  filterChipActive: { backgroundColor: colors.primaryMuted, borderColor: colors.primary },
  filterChipText: { ...typography.caption, color: colors.textSecondary },
  filterChipTextActive: { color: colors.primaryText },
  list: { paddingHorizontal: spacing.lg, paddingTop: spacing.md, paddingBottom: spacing.xxxl },
});
