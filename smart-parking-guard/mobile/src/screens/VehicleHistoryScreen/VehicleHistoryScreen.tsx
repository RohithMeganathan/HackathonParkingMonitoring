import React, { useEffect, useMemo, useState } from 'react';
import { View, Text, StyleSheet, TextInput, FlatList, Pressable } from 'react-native';
import { useNavigation } from '@react-navigation/native';
import { NativeStackNavigationProp } from '@react-navigation/native-stack';
import Icon from 'react-native-vector-icons/MaterialCommunityIcons';
import { ScreenContainer } from '@components/ScreenContainer';
import { VehicleCard } from '@components/VehicleCard';
import { LoadingState } from '@components/LoadingState';
import { ErrorState } from '@components/ErrorState';
import { EmptyState } from '@components/EmptyState';
import { colors, radius, spacing, typography } from '@theme/index';
import { useVehicles } from '@hooks/useVehicles';
import { formatDateTime } from '@utils/dateUtils';
import { RootStackParamList } from '@navigation/types';

type Nav = NativeStackNavigationProp<RootStackParamList>;
type StatusFilter = 'all' | 'authorized' | 'unauthorized';

const filters: { key: StatusFilter; label: string }[] = [
  { key: 'all', label: 'All' },
  { key: 'authorized', label: 'Authorized' },
  { key: 'unauthorized', label: 'Unauthorized' },
];

export const VehicleHistoryScreen: React.FC = () => {
  const navigation = useNavigation<Nav>();
  const [searchInput, setSearchInput] = useState('');
  const [search, setSearch] = useState('');
  const [status, setStatus] = useState<StatusFilter>('all');

  useEffect(() => {
    const timer = setTimeout(() => setSearch(searchInput.trim()), 300);
    return () => clearTimeout(timer);
  }, [searchInput]);

  const { data, isLoading, isError, refetch } = useVehicles({
    search: search || undefined,
    status,
  });

  const vehicles = useMemo(() => data?.items ?? [], [data]);
  const total = data?.total ?? vehicles.length;

  return (
    <ScreenContainer>
      <View style={styles.header}>
        <View style={styles.headerTop}>
          <View>
            <Text style={styles.eyebrow}>VEHICLE MANAGEMENT</Text>
            <Text style={styles.title}>Registry</Text>
            <Text style={styles.count}>{total} vehicle{total === 1 ? '' : 's'}</Text>
          </View>
          <Pressable
            style={styles.addButton}
            onPress={() => navigation.navigate('VehicleRegistration', undefined)}
            hitSlop={8}
          >
            <Icon name="plus" size={20} color="#fff" />
          </Pressable>
        </View>

        <View style={styles.searchWrap}>
          <Icon name="magnify" size={18} color={colors.textTertiary} />
          <TextInput
            style={styles.searchInput}
            placeholder="Search plate, owner, or department"
            placeholderTextColor={colors.textTertiary}
            value={searchInput}
            onChangeText={setSearchInput}
            autoCapitalize="characters"
          />
          {!!searchInput && (
            <Pressable onPress={() => setSearchInput('')} hitSlop={8}>
              <Icon name="close-circle" size={16} color={colors.textTertiary} />
            </Pressable>
          )}
        </View>

        <View style={styles.filterRow}>
          {filters.map(f => (
            <Pressable
              key={f.key}
              onPress={() => setStatus(f.key)}
              style={[styles.filterChip, status === f.key && styles.filterChipActive]}
            >
              <Text style={[styles.filterChipText, status === f.key && styles.filterChipTextActive]}>
                {f.label}
              </Text>
            </Pressable>
          ))}
        </View>
      </View>

      {isLoading ? (
        <LoadingState label="Loading vehicles…" />
      ) : isError ? (
        <ErrorState message="Unable to load vehicle registry." onRetry={refetch} />
      ) : vehicles.length === 0 ? (
        <EmptyState
          icon="car-off"
          title="No vehicles found"
          subtitle={
            search
              ? `No results for "${search}"`
              : 'Tap + to register an authorized vehicle for reserved parking.'
          }
        />
      ) : (
        <FlatList
          data={vehicles}
          keyExtractor={item => item.id}
          contentContainerStyle={styles.list}
          renderItem={({ item }) => (
            <VehicleCard
              plateNumber={item.plateNumber}
              subtitle={`${item.ownerName}${item.department ? ` · ${item.department}` : ''}`}
              timestamp={formatDateTime(item.updatedAt)}
              authorized={item.authorized}
              imageUrl={item.imageUrl}
              onPress={() => navigation.navigate('VehicleDetails', { vehicleId: item.id })}
            />
          )}
        />
      )}
    </ScreenContainer>
  );
};

const styles = StyleSheet.create({
  header: { paddingHorizontal: spacing.lg, paddingTop: spacing.lg },
  headerTop: { flexDirection: 'row', alignItems: 'flex-start', justifyContent: 'space-between' },
  eyebrow: { ...typography.overline, color: colors.primaryText },
  title: { ...typography.headline, color: colors.textPrimary, marginTop: 2 },
  count: { ...typography.caption, color: colors.textTertiary, marginTop: 2 },
  addButton: {
    width: 40, height: 40, borderRadius: 20, backgroundColor: colors.primary,
    alignItems: 'center', justifyContent: 'center',
  },
  searchWrap: {
    flexDirection: 'row', alignItems: 'center', backgroundColor: colors.surfaceCard,
    borderRadius: radius.md, borderWidth: 1, borderColor: colors.border,
    paddingHorizontal: spacing.md, height: 44, marginTop: spacing.lg,
  },
  searchInput: { flex: 1, ...typography.body, color: colors.textPrimary, marginLeft: spacing.sm },
  filterRow: { flexDirection: 'row', marginTop: spacing.md, marginBottom: spacing.md, gap: spacing.sm },
  filterChip: {
    paddingHorizontal: spacing.md, paddingVertical: spacing.xs + 2, borderRadius: radius.pill,
    backgroundColor: colors.surfaceCard, borderWidth: 1, borderColor: colors.border,
  },
  filterChipActive: { backgroundColor: colors.primaryMuted, borderColor: colors.primary },
  filterChipText: { ...typography.caption, color: colors.textSecondary },
  filterChipTextActive: { color: colors.primaryText },
  list: { paddingHorizontal: spacing.lg, paddingTop: spacing.sm, paddingBottom: spacing.xxxl },
});
