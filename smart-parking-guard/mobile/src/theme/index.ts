import { MD3DarkTheme } from 'react-native-paper';
import { colors } from './colors';

export * from './colors';
export * from './typography';
export * from './spacing';

export const paperTheme = {
  ...MD3DarkTheme,
  colors: {
    ...MD3DarkTheme.colors,
    primary: colors.primary,
    background: colors.background,
    surface: colors.surface,
    surfaceVariant: colors.surfaceElevated,
    error: colors.danger,
    onBackground: colors.textPrimary,
    onSurface: colors.textPrimary,
    outline: colors.border,
  },
};
