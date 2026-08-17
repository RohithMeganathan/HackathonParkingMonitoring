import React, { useEffect, useState } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  Switch,
  Pressable,
  TextInput,
  Alert,
} from 'react-native';
import { useNavigation } from '@react-navigation/native';
import { NativeStackNavigationProp } from '@react-navigation/native-stack';
import Icon from 'react-native-vector-icons/MaterialCommunityIcons';
import Slider from '@react-native-community/slider';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { ScreenContainer } from '@components/ScreenContainer';
import { StatusBadge } from '@components/StatusBadge';
import { PrimaryButton } from '@components/PrimaryButton';
import { LoadingState } from '@components/LoadingState';
import { ErrorState } from '@components/ErrorState';
import { colors, radius, spacing, typography, elevation } from '@theme/index';
import { useAuth } from '@context/AuthContext';
import { cameraApi } from '@api/cameraApi';
import { settingsApi, AppSettings } from '@api/settingsApi';
import { notificationService } from '@services/notificationService';
import { RootStackParamList } from '@navigation/types';
import { ApiError } from '@api/axiosClient';

type Nav = NativeStackNavigationProp<RootStackParamList>;

const SETTINGS_KEY = ['app-settings'];

export const SettingsScreen: React.FC = () => {
  const navigation = useNavigation<Nav>();
  const queryClient = useQueryClient();
  const { user, logout } = useAuth();
  const { data: cameras, refetch: refetchCameras } = useQuery({
    queryKey: ['cameras'],
    queryFn: cameraApi.getStatus,
  });
  const {
    data: settings,
    isLoading,
    isError,
    refetch,
  } = useQuery({
    queryKey: SETTINGS_KEY,
    queryFn: settingsApi.get,
  });

  const [draft, setDraft] = useState<AppSettings | null>(null);
  const [cameraPassword, setCameraPassword] = useState('');
  const [alertsEnabled, setAlertsEnabled] = useState(true);
  const [soundEnabled, setSoundEnabled] = useState(true);
  const [saveMessage, setSaveMessage] = useState<string | null>(null);

  useEffect(() => {
    if (settings) setDraft(settings);
  }, [settings]);

  const saveMutation = useMutation({
    mutationFn: () => {
      if (!draft) return Promise.reject(new Error('No settings loaded'));
      return settingsApi.update({
        cameraType: draft.cameraType,
        cameraUrl: draft.cameraUrl,
        cameraUsername: draft.cameraUsername,
        cameraPassword: cameraPassword || undefined,
        vehicleConfidenceThreshold: draft.vehicleConfidenceThreshold,
        ocrConfidenceThreshold: draft.ocrConfidenceThreshold,
        licensePlateConfidenceThreshold: draft.licensePlateConfidenceThreshold,
        detectionCooldownSeconds: draft.detectionCooldownSeconds,
        liveMonitoringEnabled: draft.liveMonitoringEnabled,
        liveIntervalSeconds: draft.liveIntervalSeconds,
      });
    },
    onSuccess: data => {
      setDraft(data);
      setCameraPassword('');
      setSaveMessage('Settings saved');
      queryClient.setQueryData(SETTINGS_KEY, data);
      refetchCameras();
    },
    onError: (err: unknown) => {
      Alert.alert('Save failed', (err as ApiError).message ?? 'Unable to save settings.');
    },
  });

  const testCamera = useMutation({
    mutationFn: () => cameraApi.testConnection(cameras?.[0]?.id ?? 'primary'),
    onSuccess: result => {
      Alert.alert(
        result.success ? 'Camera OK' : 'Camera test failed',
        result.message ?? (result.success ? 'Frame captured successfully.' : 'Check camera URL/credentials.'),
      );
      refetchCameras();
    },
    onError: (err: unknown) => {
      Alert.alert('Camera test failed', (err as ApiError).message ?? 'Unable to reach camera.');
    },
  });

  const toggleAlerts = (v: boolean) => {
    setAlertsEnabled(v);
    notificationService.setAlertsEnabled(v);
  };

  const toggleSound = (v: boolean) => {
    setSoundEnabled(v);
    notificationService.setSoundEnabled(v);
  };

  if (isLoading || !draft) {
    return (
      <ScreenContainer edges={['left', 'right']}>
        <LoadingState label="Loading settings…" />
      </ScreenContainer>
    );
  }

  if (isError) {
    return (
      <ScreenContainer edges={['left', 'right']}>
        <ErrorState message="Unable to load settings." onRetry={refetch} />
      </ScreenContainer>
    );
  }

  const patch = <K extends keyof AppSettings>(key: K, value: AppSettings[K]) => {
    setDraft(prev => (prev ? { ...prev, [key]: value } : prev));
    setSaveMessage(null);
  };

  return (
    <ScreenContainer edges={['left', 'right']}>
      <ScrollView contentContainerStyle={styles.scroll} keyboardShouldPersistTaps="handled">
        <SectionHeader icon="cctv" title="Camera Settings" />
        <View style={styles.card}>
          {(cameras ?? []).length === 0 ? (
            <Text style={styles.emptyText}>No cameras configured yet.</Text>
          ) : (
            cameras!.map((cam, idx) => (
              <View key={cam.id} style={[styles.row, idx < cameras!.length - 1 && styles.rowBorder]}>
                <View style={{ flex: 1 }}>
                  <Text style={styles.rowLabel}>{cam.name}</Text>
                  <Text style={styles.rowSub}>
                    {cam.location} · {draft.cameraType}
                  </Text>
                </View>
                <StatusBadge
                  label={cam.status === 'online' ? 'Connected' : 'Offline'}
                  tone={cam.status === 'online' ? 'success' : 'danger'}
                  compact
                />
              </View>
            ))
          )}

          <Text style={styles.fieldLabel}>CAMERA TYPE</Text>
          <View style={styles.typeRow}>
            {(['demo', 'http', 'rtsp'] as const).map(type => (
              <Pressable
                key={type}
                onPress={() => patch('cameraType', type)}
                style={[styles.typeChip, draft.cameraType === type && styles.typeChipActive]}
              >
                <Text
                  style={[
                    styles.typeChipText,
                    draft.cameraType === type && styles.typeChipTextActive,
                  ]}
                >
                  {type.toUpperCase()}
                </Text>
              </Pressable>
            ))}
          </View>

          {draft.cameraType !== 'demo' && (
            <>
              <Text style={styles.fieldLabel}>STREAM URL</Text>
              <TextInput
                style={styles.input}
                value={draft.cameraUrl}
                onChangeText={v => patch('cameraUrl', v)}
                placeholder="http://192.168.1.10/video"
                placeholderTextColor={colors.textTertiary}
                autoCapitalize="none"
              />
              <Text style={styles.fieldLabel}>USERNAME (optional)</Text>
              <TextInput
                style={styles.input}
                value={draft.cameraUsername}
                onChangeText={v => patch('cameraUsername', v)}
                placeholder="camera user"
                placeholderTextColor={colors.textTertiary}
                autoCapitalize="none"
              />
              <Text style={styles.fieldLabel}>
                PASSWORD {draft.hasCameraPassword ? '(saved — leave blank to keep)' : ''}
              </Text>
              <TextInput
                style={styles.input}
                value={cameraPassword}
                onChangeText={setCameraPassword}
                placeholder="••••••••"
                placeholderTextColor={colors.textTertiary}
                secureTextEntry
                autoCapitalize="none"
              />
            </>
          )}

          <PrimaryButton
            label="TEST CAMERA"
            variant="outline"
            loading={testCamera.isPending}
            onPress={() => testCamera.mutate()}
            style={{ marginTop: spacing.md }}
          />

          <Pressable
            style={styles.linkRow}
            onPress={() => navigation.navigate('ParkingZoneConfig')}
          >
            <Icon name="vector-polygon" size={16} color={colors.primaryText} />
            <Text style={styles.linkText}>Configure Parking Zones</Text>
            <Icon name="chevron-right" size={18} color={colors.textTertiary} style={{ marginLeft: 'auto' }} />
          </Pressable>
        </View>

        <SectionHeader icon="brain" title="AI Settings" />
        <View style={styles.card}>
          <SliderRow
            label="Vehicle Confidence Threshold"
            value={draft.vehicleConfidenceThreshold}
            onValueChange={v => patch('vehicleConfidenceThreshold', Number(v.toFixed(2)))}
          />
          <SliderRow
            label="OCR Confidence Threshold"
            value={draft.ocrConfidenceThreshold}
            onValueChange={v => patch('ocrConfidenceThreshold', Number(v.toFixed(2)))}
          />
          <SliderRow
            label="Plate Detector Threshold"
            value={draft.licensePlateConfidenceThreshold}
            onValueChange={v => patch('licensePlateConfidenceThreshold', Number(v.toFixed(2)))}
            min={0.1}
          />
          <View style={styles.row}>
            <Text style={styles.rowLabel}>Detection Cooldown</Text>
            <Text style={styles.rowValue}>{draft.detectionCooldownSeconds}s</Text>
          </View>
          <Slider
            minimumValue={5}
            maximumValue={120}
            step={5}
            value={draft.detectionCooldownSeconds}
            onValueChange={v => patch('detectionCooldownSeconds', Math.round(v))}
            minimumTrackTintColor={colors.primary}
            maximumTrackTintColor={colors.surfaceElevated}
            thumbTintColor={colors.primary}
          />
          <View style={[styles.row, { marginTop: spacing.md }]}>
            <Text style={styles.rowLabel}>Live Monitoring</Text>
            <Switch
              value={draft.liveMonitoringEnabled}
              onValueChange={v => patch('liveMonitoringEnabled', v)}
              trackColor={{ false: colors.surfaceElevated, true: colors.primaryMuted }}
              thumbColor={draft.liveMonitoringEnabled ? colors.primary : colors.textTertiary}
            />
          </View>
          <View style={styles.row}>
            <Text style={styles.rowLabel}>Live Interval</Text>
            <Text style={styles.rowValue}>{draft.liveIntervalSeconds}s</Text>
          </View>
          <Slider
            minimumValue={1}
            maximumValue={15}
            step={1}
            value={draft.liveIntervalSeconds}
            onValueChange={v => patch('liveIntervalSeconds', Math.round(v))}
            minimumTrackTintColor={colors.primary}
            maximumTrackTintColor={colors.surfaceElevated}
            thumbTintColor={colors.primary}
          />
        </View>

        <SectionHeader icon="bell-outline" title="Notification Settings" />
        <View style={styles.card}>
          <View style={styles.row}>
            <Text style={styles.rowLabel}>Enable Alerts</Text>
            <Switch
              value={alertsEnabled}
              onValueChange={toggleAlerts}
              trackColor={{ false: colors.surfaceElevated, true: colors.primaryMuted }}
              thumbColor={alertsEnabled ? colors.primary : colors.textTertiary}
            />
          </View>
          <View style={[styles.row, styles.rowBorder]}>
            <Text style={styles.rowLabel}>Alert Sound</Text>
            <Switch
              value={soundEnabled}
              onValueChange={toggleSound}
              trackColor={{ false: colors.surfaceElevated, true: colors.primaryMuted }}
              thumbColor={soundEnabled ? colors.primary : colors.textTertiary}
            />
          </View>
        </View>

        <PrimaryButton
          label="SAVE SETTINGS"
          loading={saveMutation.isPending}
          onPress={() => saveMutation.mutate()}
          style={{ marginTop: spacing.xl }}
        />
        {!!saveMessage && <Text style={styles.saveHint}>{saveMessage}</Text>}

        <SectionHeader icon="account-outline" title="Account Settings" />
        <View style={styles.card}>
          <View style={[styles.row, styles.rowBorder]}>
            <View>
              <Text style={styles.rowLabel}>{user?.name ?? 'Security Officer'}</Text>
              <Text style={styles.rowSub}>{user?.email}</Text>
            </View>
            <StatusBadge label={user?.role?.replace('_', ' ') ?? 'viewer'} tone="info" compact />
          </View>
          <Pressable style={styles.logoutRow} onPress={logout}>
            <Icon name="logout" size={16} color={colors.dangerText} />
            <Text style={styles.logoutText}>Log Out</Text>
          </Pressable>
        </View>
      </ScrollView>
    </ScreenContainer>
  );
};

const SectionHeader: React.FC<{ icon: string; title: string }> = ({ icon, title }) => (
  <View style={styles.sectionHeader}>
    <Icon name={icon} size={15} color={colors.textTertiary} />
    <Text style={styles.sectionHeaderText}>{title}</Text>
  </View>
);

const SliderRow: React.FC<{
  label: string;
  value: number;
  onValueChange: (v: number) => void;
  min?: number;
}> = ({ label, value, onValueChange, min = 0.2 }) => (
  <View style={{ marginBottom: spacing.lg }}>
    <View style={styles.row}>
      <Text style={styles.rowLabel}>{label}</Text>
      <Text style={styles.rowValue}>{Math.round(value * 100)}%</Text>
    </View>
    <Slider
      minimumValue={min}
      maximumValue={0.99}
      step={0.01}
      value={value}
      onValueChange={onValueChange}
      minimumTrackTintColor={colors.primary}
      maximumTrackTintColor={colors.surfaceElevated}
      thumbTintColor={colors.primary}
    />
  </View>
);

const styles = StyleSheet.create({
  scroll: { padding: spacing.lg, paddingBottom: spacing.xxxl },
  sectionHeader: { flexDirection: 'row', alignItems: 'center', marginTop: spacing.xl, marginBottom: spacing.md },
  sectionHeaderText: { ...typography.overline, color: colors.textTertiary, marginLeft: spacing.sm },
  card: {
    backgroundColor: colors.surfaceCard, borderRadius: radius.lg, borderWidth: 1, borderColor: colors.border,
    padding: spacing.lg, ...elevation.card,
  },
  row: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', paddingVertical: spacing.sm },
  rowBorder: { borderBottomWidth: 1, borderBottomColor: colors.divider, paddingBottom: spacing.md, marginBottom: spacing.sm },
  rowLabel: { ...typography.bodyStrong, color: colors.textPrimary },
  rowSub: { ...typography.caption, color: colors.textTertiary, marginTop: 2 },
  rowValue: { ...typography.bodyStrong, color: colors.primaryText },
  fieldLabel: { ...typography.overline, color: colors.textTertiary, marginTop: spacing.md, marginBottom: spacing.sm },
  input: {
    backgroundColor: colors.surfaceElevated, borderRadius: radius.md, borderWidth: 1, borderColor: colors.border,
    paddingHorizontal: spacing.md, height: 44, ...typography.body, color: colors.textPrimary, marginBottom: spacing.sm,
  },
  typeRow: { flexDirection: 'row', gap: spacing.sm, marginBottom: spacing.sm },
  typeChip: {
    paddingHorizontal: spacing.md, paddingVertical: spacing.sm, borderRadius: radius.pill,
    backgroundColor: colors.surfaceElevated, borderWidth: 1, borderColor: colors.border,
  },
  typeChipActive: { backgroundColor: colors.primaryMuted, borderColor: colors.primary },
  typeChipText: { ...typography.caption, color: colors.textSecondary },
  typeChipTextActive: { color: colors.primaryText },
  linkRow: {
    flexDirection: 'row', alignItems: 'center', marginTop: spacing.md, paddingTop: spacing.md,
    borderTopWidth: 1, borderTopColor: colors.divider,
  },
  linkText: { ...typography.bodyStrong, color: colors.primaryText, marginLeft: spacing.sm },
  logoutRow: { flexDirection: 'row', alignItems: 'center', justifyContent: 'center', paddingTop: spacing.md },
  logoutText: { ...typography.bodyStrong, color: colors.dangerText, marginLeft: spacing.sm },
  emptyText: { ...typography.body, color: colors.textTertiary },
  saveHint: { ...typography.caption, color: colors.successText, textAlign: 'center', marginTop: spacing.sm },
});
