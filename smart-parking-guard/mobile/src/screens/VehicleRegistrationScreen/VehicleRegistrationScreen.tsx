import React, { useEffect, useState } from 'react';
import { View, Text, StyleSheet, TextInput, ScrollView, Pressable, Switch, Alert } from 'react-native';
import { useRoute, RouteProp, useNavigation } from '@react-navigation/native';
import { NativeStackNavigationProp } from '@react-navigation/native-stack';
import Icon from 'react-native-vector-icons/MaterialCommunityIcons';
import { ScreenContainer } from '@components/ScreenContainer';
import { PrimaryButton } from '@components/PrimaryButton';
import { colors, radius, spacing, typography } from '@theme/index';
import { useVehicle, useVehicleMutations } from '@hooks/useVehicles';
import { validateVehicleForm, FieldError, isPlausiblePlate } from '@utils/validation';
import { VehicleType } from '@types/vehicle';
import { RootStackParamList } from '@navigation/types';
import { ApiError } from '@api/axiosClient';

type Route = RouteProp<RootStackParamList, 'VehicleRegistration'>;
type Nav = NativeStackNavigationProp<RootStackParamList>;

const vehicleTypes: VehicleType[] = ['car', 'suv', 'van', 'truck', 'bike', 'other'];

export const VehicleRegistrationScreen: React.FC = () => {
  const { params } = useRoute<Route>();
  const navigation = useNavigation<Nav>();
  const vehicleId = params?.vehicleId;
  const isEditing = !!vehicleId;

  const { data: existing } = useVehicle(vehicleId);
  const { create, update, remove } = useVehicleMutations();

  const [plateNumber, setPlateNumber] = useState('');
  const [ownerName, setOwnerName] = useState('');
  const [employeeId, setEmployeeId] = useState('');
  const [department, setDepartment] = useState('');
  const [vehicleType, setVehicleType] = useState<VehicleType>('car');
  const [authorized, setAuthorized] = useState(true);
  const [errors, setErrors] = useState<FieldError[]>([]);
  const [submitError, setSubmitError] = useState<string | null>(null);

  useEffect(() => {
    navigation.setOptions({
      headerTitle: isEditing ? 'Edit Vehicle' : 'Register Vehicle',
    });
  }, [navigation, isEditing]);

  useEffect(() => {
    if (existing) {
      setPlateNumber(existing.plateNumber);
      setOwnerName(existing.ownerName);
      setEmployeeId(existing.employeeId);
      setDepartment(existing.department);
      setVehicleType(existing.vehicleType);
      setAuthorized(existing.authorized);
    }
  }, [existing]);

  const errorFor = (field: string) => errors.find(e => e.field === field)?.message;

  const handleSave = () => {
    const validation = validateVehicleForm({ plateNumber, ownerName, employeeId, department });
    setErrors(validation);
    setSubmitError(null);
    if (validation.length > 0) return;

    const payload = {
      plateNumber: plateNumber.trim().toUpperCase(),
      ownerName: ownerName.trim(),
      employeeId: employeeId.trim(),
      department: department.trim(),
      vehicleType,
      authorized,
    };

    const onError = (err: unknown) => setSubmitError((err as ApiError).message ?? 'Unable to save vehicle.');
    const onSuccess = () => navigation.goBack();

    if (isEditing && vehicleId) {
      update.mutate({ id: vehicleId, payload }, { onSuccess, onError });
    } else {
      create.mutate(payload, { onSuccess, onError });
    }
  };

  const handleDelete = () => {
    if (!vehicleId) return;
    Alert.alert('Delete Vehicle', `Remove ${plateNumber || 'this vehicle'} from the registry?`, [
      { text: 'Cancel', style: 'cancel' },
      {
        text: 'Delete',
        style: 'destructive',
        onPress: () =>
          remove.mutate(vehicleId, {
            onSuccess: () => navigation.goBack(),
            onError: (err: unknown) =>
              setSubmitError((err as ApiError).message ?? 'Unable to delete vehicle.'),
          }),
      },
    ]);
  };

  const saving = create.isPending || update.isPending;
  const plateHint =
    plateNumber.trim().length > 0 && !isPlausiblePlate(plateNumber)
      ? 'Plate looks unusual — double-check format (e.g. TN01AB1234)'
      : null;

  return (
    <ScreenContainer edges={['left', 'right']}>
      <ScrollView contentContainerStyle={styles.scroll} keyboardShouldPersistTaps="handled">
        <FormField
          label="PLATE NUMBER"
          value={plateNumber}
          onChangeText={setPlateNumber}
          placeholder="TN01AB1234"
          autoCapitalize="characters"
          error={errorFor('plateNumber')}
          hint={plateHint}
        />
        <FormField
          label="OWNER NAME"
          value={ownerName}
          onChangeText={setOwnerName}
          placeholder="Full name"
          error={errorFor('ownerName')}
        />
        <FormField
          label="EMPLOYEE ID"
          value={employeeId}
          onChangeText={setEmployeeId}
          placeholder="EMP1024"
          autoCapitalize="characters"
          error={errorFor('employeeId')}
        />
        <FormField
          label="DEPARTMENT"
          value={department}
          onChangeText={setDepartment}
          placeholder="IT, Operations, etc."
          error={errorFor('department')}
        />

        <Text style={styles.label}>VEHICLE TYPE</Text>
        <View style={styles.typeGrid}>
          {vehicleTypes.map(t => (
            <Pressable
              key={t}
              onPress={() => setVehicleType(t)}
              style={[styles.typeChip, vehicleType === t && styles.typeChipActive]}
            >
              <Text style={[styles.typeChipText, vehicleType === t && styles.typeChipTextActive]}>
                {t.charAt(0).toUpperCase() + t.slice(1)}
              </Text>
            </Pressable>
          ))}
        </View>

        <View style={styles.switchRow}>
          <View>
            <Text style={styles.label}>AUTHORIZED</Text>
            <Text style={styles.switchHint}>Allow entry to reserved parking zones</Text>
          </View>
          <Switch
            value={authorized}
            onValueChange={setAuthorized}
            trackColor={{ false: colors.surfaceElevated, true: colors.successMuted }}
            thumbColor={authorized ? colors.success : colors.textTertiary}
          />
        </View>

        {!!submitError && (
          <View style={styles.submitErrorBox}>
            <Icon name="alert-circle-outline" size={16} color={colors.dangerText} />
            <Text style={styles.submitErrorText}>{submitError}</Text>
          </View>
        )}

        <PrimaryButton
          label="SAVE VEHICLE"
          onPress={handleSave}
          loading={saving}
          style={{ marginTop: spacing.xl }}
        />

        {isEditing && (
          <PrimaryButton
            label="DELETE VEHICLE"
            variant="outline"
            onPress={handleDelete}
            loading={remove.isPending}
            style={{ marginTop: spacing.md, borderColor: colors.danger }}
          />
        )}
      </ScrollView>
    </ScreenContainer>
  );
};

interface FormFieldProps {
  label: string;
  value: string;
  onChangeText: (v: string) => void;
  placeholder?: string;
  autoCapitalize?: 'none' | 'characters' | 'words';
  error?: string;
  hint?: string | null;
}

const FormField: React.FC<FormFieldProps> = ({
  label,
  value,
  onChangeText,
  placeholder,
  autoCapitalize,
  error,
  hint,
}) => (
  <View style={{ marginBottom: spacing.lg }}>
    <Text style={styles.label}>{label}</Text>
    <TextInput
      style={[styles.input, !!error && styles.inputError]}
      value={value}
      onChangeText={onChangeText}
      placeholder={placeholder}
      placeholderTextColor={colors.textTertiary}
      autoCapitalize={autoCapitalize}
    />
    {!!error && <Text style={styles.errorText}>{error}</Text>}
    {!error && !!hint && <Text style={styles.hintText}>{hint}</Text>}
  </View>
);

const styles = StyleSheet.create({
  scroll: { padding: spacing.lg, paddingBottom: spacing.xxxl },
  label: { ...typography.overline, color: colors.textTertiary, marginBottom: spacing.sm },
  input: {
    backgroundColor: colors.surfaceCard, borderRadius: radius.md, borderWidth: 1, borderColor: colors.border,
    paddingHorizontal: spacing.lg, height: 50, ...typography.body, color: colors.textPrimary,
  },
  inputError: { borderColor: colors.danger },
  errorText: { ...typography.caption, color: colors.dangerText, marginTop: spacing.xs },
  hintText: { ...typography.caption, color: colors.warningText, marginTop: spacing.xs },
  typeGrid: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm, marginBottom: spacing.lg },
  typeChip: {
    paddingHorizontal: spacing.md, paddingVertical: spacing.sm, borderRadius: radius.pill,
    backgroundColor: colors.surfaceCard, borderWidth: 1, borderColor: colors.border,
  },
  typeChipActive: { backgroundColor: colors.primaryMuted, borderColor: colors.primary },
  typeChipText: { ...typography.caption, color: colors.textSecondary },
  typeChipTextActive: { color: colors.primaryText },
  switchRow: {
    flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between',
    backgroundColor: colors.surfaceCard, borderRadius: radius.md, borderWidth: 1, borderColor: colors.border,
    padding: spacing.lg,
  },
  switchHint: { ...typography.caption, color: colors.textTertiary, marginTop: 2 },
  submitErrorBox: {
    flexDirection: 'row', alignItems: 'center', backgroundColor: colors.dangerMuted,
    borderRadius: radius.md, padding: spacing.md, marginTop: spacing.lg,
  },
  submitErrorText: { ...typography.caption, color: colors.dangerText, marginLeft: spacing.sm, flex: 1 },
});
