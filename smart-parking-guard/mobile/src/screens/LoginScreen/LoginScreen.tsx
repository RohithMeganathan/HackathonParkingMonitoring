import React, { useState } from 'react';
import {
  View,
  Text,
  TextInput,
  StyleSheet,
  KeyboardAvoidingView,
  Platform,
  ScrollView,
  Pressable,
} from 'react-native';
import Icon from 'react-native-vector-icons/MaterialCommunityIcons';
import { ScreenContainer } from '@components/ScreenContainer';
import { PrimaryButton } from '@components/PrimaryButton';
import { colors, radius, spacing, typography } from '@theme/index';
import { useAuth } from '@context/AuthContext';
import { validateLogin, FieldError } from '@utils/validation';
import { ApiError } from '@api/axiosClient';

export const LoginScreen: React.FC = () => {
  const { login } = useAuth();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [errors, setErrors] = useState<FieldError[]>([]);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const errorFor = (field: string) => errors.find(e => e.field === field)?.message;

  const handleSubmit = async () => {
    const validation = validateLogin(email, password);
    setErrors(validation);
    setSubmitError(null);
    if (validation.length > 0) return;

    setLoading(true);
    try {
      await login({ email: email.trim(), password });
    } catch (err) {
      const apiErr = err as ApiError;
      setSubmitError(apiErr.message ?? 'Login failed. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <ScreenContainer>
      <KeyboardAvoidingView
        behavior={Platform.OS === 'ios' ? 'padding' : undefined}
        style={{ flex: 1 }}
      >
        <ScrollView
          contentContainerStyle={styles.scroll}
          keyboardShouldPersistTaps="handled"
        >
          <View style={styles.header}>
            <View style={styles.badge}>
              <Icon name="shield-lock-outline" size={30} color={colors.primary} />
            </View>
            <Text style={styles.title}>Security Sign In</Text>
            <Text style={styles.subtitle}>Smart Parking Guard control center</Text>
          </View>

          <View style={styles.form}>
            <Text style={styles.label}>EMAIL</Text>
            <View style={[styles.inputWrap, errorFor('email') && styles.inputError]}>
              <Icon name="email-outline" size={18} color={colors.textTertiary} />
              <TextInput
                style={styles.input}
                placeholder="you@organization.com"
                placeholderTextColor={colors.textTertiary}
                value={email}
                onChangeText={setEmail}
                autoCapitalize="none"
                keyboardType="email-address"
                autoCorrect={false}
              />
            </View>
            {!!errorFor('email') && <Text style={styles.errorText}>{errorFor('email')}</Text>}

            <Text style={[styles.label, { marginTop: spacing.lg }]}>PASSWORD</Text>
            <View style={[styles.inputWrap, errorFor('password') && styles.inputError]}>
              <Icon name="lock-outline" size={18} color={colors.textTertiary} />
              <TextInput
                style={styles.input}
                placeholder="••••••••"
                placeholderTextColor={colors.textTertiary}
                value={password}
                onChangeText={setPassword}
                secureTextEntry={!showPassword}
                autoCapitalize="none"
              />
              <Pressable onPress={() => setShowPassword(v => !v)} hitSlop={10}>
                <Icon
                  name={showPassword ? 'eye-off-outline' : 'eye-outline'}
                  size={18}
                  color={colors.textTertiary}
                />
              </Pressable>
            </View>
            {!!errorFor('password') && <Text style={styles.errorText}>{errorFor('password')}</Text>}

            {!!submitError && (
              <View style={styles.submitErrorBox}>
                <Icon name="alert-circle-outline" size={16} color={colors.dangerText} />
                <Text style={styles.submitErrorText}>{submitError}</Text>
              </View>
            )}

            <PrimaryButton
              label="LOGIN"
              onPress={handleSubmit}
              loading={loading}
              style={{ marginTop: spacing.xl }}
            />
          </View>

          <View style={styles.footer}>
            <Icon name="shield-check-outline" size={14} color={colors.textTertiary} />
            <Text style={styles.footerText}>
              Demo: admin@smartparking.guard / admin123
            </Text>
          </View>
        </ScrollView>
      </KeyboardAvoidingView>
    </ScreenContainer>
  );
};

const styles = StyleSheet.create({
  scroll: { flexGrow: 1, padding: spacing.xxl, justifyContent: 'center' },
  header: { alignItems: 'center', marginBottom: spacing.xxxl },
  badge: {
    width: 64, height: 64, borderRadius: 20, backgroundColor: colors.primaryMuted,
    alignItems: 'center', justifyContent: 'center', marginBottom: spacing.lg,
  },
  title: { ...typography.headline, color: colors.textPrimary },
  subtitle: { ...typography.body, color: colors.textSecondary, marginTop: spacing.xs },
  form: {},
  label: { ...typography.overline, color: colors.textTertiary, marginBottom: spacing.sm },
  inputWrap: {
    flexDirection: 'row', alignItems: 'center', backgroundColor: colors.surfaceCard,
    borderRadius: radius.md, borderWidth: 1, borderColor: colors.border,
    paddingHorizontal: spacing.lg, height: 52,
  },
  inputError: { borderColor: colors.danger },
  input: { flex: 1, ...typography.body, color: colors.textPrimary, marginLeft: spacing.md },
  errorText: { ...typography.caption, color: colors.dangerText, marginTop: spacing.xs },
  submitErrorBox: {
    flexDirection: 'row', alignItems: 'center', backgroundColor: colors.dangerMuted,
    borderRadius: radius.md, padding: spacing.md, marginTop: spacing.lg,
  },
  submitErrorText: { ...typography.caption, color: colors.dangerText, marginLeft: spacing.sm, flex: 1 },
  footer: {
    flexDirection: 'row', alignItems: 'center', justifyContent: 'center', marginTop: spacing.xxxl,
  },
  footerText: { ...typography.caption, color: colors.textTertiary, marginLeft: spacing.sm },
});
