import React from 'react';
import { View, Text, StyleSheet, ScrollView, RefreshControl, Pressable } from 'react-native';
import { useNavigation } from '@react-navigation/native';
import { NativeStackNavigationProp } from '@react-navigation/native-stack';
import Icon from 'react-native-vector-icons/MaterialCommunityIcons';
import { ScreenContainer } from '@components/ScreenContainer';
import { CameraStatus } from '@components/CameraStatus';
import { StatCard } from '@components/StatCard';
import { DetectionCard } from '@components/DetectionCard';
import { PrimaryButton } from '@components/PrimaryButton';
import { LoadingState } from '@components/LoadingState';
import { ErrorState } from '@components/ErrorState';
import { colors, radius, spacing, typography, elevation } from '@theme/index';
import { useDashboard } from '@hooks/useDashboard';
import { formatTime } from '@utils/dateUtils';
import { RootStackParamList } from '@navigation/types';
import { useAuth } from '@context/AuthContext';

type Nav = NativeStackNavigationProp<RootStackParamList>;

export const DashboardScreen: React.FC = () => {
  const navigation = useNavigation<Nav>();
  const { user } = useAuth();
  const { data, isLoading, isError, refetch, isRefetching } = useDashboard();

  if (isLoading) {
    return (
      <ScreenContainer>
        <LoadingState label="Loading dashboard…" />
      </ScreenContainer>
    );
  }

  if (isError || !data) {
    return (
      <ScreenContainer>
        <ErrorState message="Unable to load dashboard data." onRetry={refetch} />
      </ScreenContainer>
    );
  }

  return (
    <ScreenContainer>
      <ScrollView
        contentContainerStyle={styles.scroll}
        refreshControl={<RefreshControl refreshing={isRefetching} onRefresh={refetch} tintColor={colors.primary} />}
      >
        {/* Header */}
        <View style={styles.header}>
          <View>
            <Text style={styles.eyebrow}>SECURITY OVERVIEW</Text>
            <Text style={styles.greeting}>{user?.name ? `Welcome, ${user.name.split(' ')[0]}` : 'Welcome back'}</Text>
          </View>
          <Pressable
            style={styles.settingsButton}
            onPress={() => navigation.navigate('Settings')}
            hitSlop={10}
          >
            <Icon name="cog-outline" size={20} color={colors.textSecondary} />
          </Pressable>
        </View>

        <CameraStatus online={data.systemOnline} cameraStatus={data.cameraStatus} />

        {/* Stats grid */}
        <View style={styles.statsGrid}>
          <View style={styles.statsRow}>
            <StatCard value={data.vehiclesToday} label="Vehicles Today" icon="car-multiple" />
            <StatCard value={data.authorizedToday} label="Authorized" icon="check-decagram-outline" tone="success" />
          </View>
          <View style={styles.statsRow}>
            <StatCard value={data.unauthorizedToday} label="Unauthorized" icon="alert-octagon-outline" tone="danger" />
            <StatCard value={data.activeAlerts} label="Active Alerts" icon="bell-ring-outline" tone="warning" />
          </View>
        </View>

        {/* Repeat offenders */}
        {(data.repeatOffenders?.length ?? 0) > 0 && (
          <View style={styles.repeatSection}>
            <Text style={styles.sectionLabel}>REPEAT OFFENDERS</Text>
            {data.repeatOffenders.map(item => (
              <View key={item.plateNumber} style={styles.repeatRow}>
                <View style={styles.repeatIcon}>
                  <Icon name="car-emergency" size={16} color={colors.dangerText} />
                </View>
                <View style={{ flex: 1 }}>
                  <Text style={styles.repeatPlate}>{item.plateNumber}</Text>
                  <Text style={styles.repeatMeta}>
                    {item.ownerName ? `${item.ownerName} · ` : ''}
                    {item.violations} violation{item.violations === 1 ? '' : 's'} today
                  </Text>
                </View>
              </View>
            ))}
          </View>
        )}

        {/* Active alert */}
        {data.latestAlert && data.latestAlert.status === 'active' && (
          <Pressable
            style={styles.alertCard}
            onPress={() => navigation.navigate('AlertDetails', { alertId: data.latestAlert!.id })}
          >
            <View style={styles.alertHeader}>
              <Icon name="alert-decagram" size={18} color={colors.dangerText} />
              <Text style={styles.alertTitle}>UNAUTHORIZED VEHICLE</Text>
            </View>

            <View style={styles.alertGrid}>
              <View style={styles.alertField}>
                <Text style={styles.alertFieldLabel}>Plate</Text>
                <Text style={styles.alertFieldValuePlate}>{data.latestAlert.plateNumber}</Text>
              </View>
              <View style={styles.alertField}>
                <Text style={styles.alertFieldLabel}>Zone</Text>
                <Text style={styles.alertFieldValue}>{data.latestAlert.zone}</Text>
              </View>
              <View style={styles.alertField}>
                <Text style={styles.alertFieldLabel}>Time</Text>
                <Text style={styles.alertFieldValue}>{formatTime(data.latestAlert.detectedAt)}</Text>
              </View>
              <View style={styles.alertField}>
                <Text style={styles.alertFieldLabel}>Confidence</Text>
                <Text style={styles.alertFieldValue}>{Math.round(data.latestAlert.ocrConfidence * 100)}%</Text>
              </View>
            </View>

            <PrimaryButton
              label="VIEW EVIDENCE"
              variant="danger"
              onPress={() => navigation.navigate('AlertDetails', { alertId: data.latestAlert!.id })}
              style={{ marginTop: spacing.md }}
            />
          </Pressable>
        )}

        {/* Latest detection */}
        {data.latestDetection ? (
          <View style={styles.sectionSpacer}>
            <DetectionCard detection={data.latestDetection} />
          </View>
        ) : (
          <View style={styles.noDetection}>
            <Icon name="camera-outline" size={20} color={colors.textTertiary} />
            <Text style={styles.noDetectionText}>No detections yet today</Text>
          </View>
        )}
      </ScrollView>
    </ScreenContainer>
  );
};

const styles = StyleSheet.create({
  scroll: { padding: spacing.lg, paddingBottom: spacing.xxxl },
  header: {
    flexDirection: 'row', alignItems: 'flex-start', justifyContent: 'space-between', marginBottom: spacing.lg,
  },
  eyebrow: { ...typography.overline, color: colors.primaryText },
  greeting: { ...typography.headline, color: colors.textPrimary, marginTop: 2 },
  settingsButton: {
    width: 38, height: 38, borderRadius: 19, backgroundColor: colors.surfaceCard,
    borderWidth: 1, borderColor: colors.border, alignItems: 'center', justifyContent: 'center',
  },
  statsGrid: { marginTop: spacing.lg },
  statsRow: { flexDirection: 'row', gap: spacing.md, marginBottom: spacing.md },
  sectionLabel: { ...typography.overline, color: colors.textTertiary, marginBottom: spacing.md },
  repeatSection: {
    marginTop: spacing.md,
    backgroundColor: colors.surfaceCard,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: colors.border,
    padding: spacing.lg,
    ...elevation.card,
  },
  repeatRow: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: spacing.md,
  },
  repeatIcon: {
    width: 32,
    height: 32,
    borderRadius: radius.sm,
    backgroundColor: colors.dangerMuted,
    alignItems: 'center',
    justifyContent: 'center',
    marginRight: spacing.md,
  },
  repeatPlate: { ...typography.mono, fontSize: 15, color: colors.textPrimary },
  repeatMeta: { ...typography.caption, color: colors.textSecondary, marginTop: 2 },
  alertCard: {
    marginTop: spacing.lg,
    backgroundColor: colors.dangerMuted,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: colors.danger + '55',
    padding: spacing.lg,
    ...elevation.card,
  },
  alertHeader: { flexDirection: 'row', alignItems: 'center', marginBottom: spacing.lg },
  alertTitle: { ...typography.overline, color: colors.dangerText, marginLeft: spacing.sm },
  alertGrid: { flexDirection: 'row', flexWrap: 'wrap' },
  alertField: { width: '50%', marginBottom: spacing.md },
  alertFieldLabel: { ...typography.caption, color: colors.textTertiary, marginBottom: 2 },
  alertFieldValue: { ...typography.bodyStrong, color: colors.textPrimary },
  alertFieldValuePlate: { ...typography.mono, fontSize: 17, color: colors.textPrimary },
  sectionSpacer: { marginTop: spacing.lg },
  noDetection: {
    marginTop: spacing.lg, alignItems: 'center', flexDirection: 'row', justifyContent: 'center',
    padding: spacing.xl, backgroundColor: colors.surfaceCard, borderRadius: radius.lg,
    borderWidth: 1, borderColor: colors.border, borderStyle: 'dashed',
  },
  noDetectionText: { ...typography.body, color: colors.textTertiary, marginLeft: spacing.sm },
});
