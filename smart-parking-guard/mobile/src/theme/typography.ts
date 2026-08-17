import { Platform } from 'react-native';

const fontFamily = Platform.select({
  android: 'sans-serif',
  ios: 'System',
  default: 'System',
});

const fontFamilyMedium = Platform.select({
  android: 'sans-serif-medium',
  ios: 'System',
  default: 'System',
});

export const typography = {
  fontFamily,
  fontFamilyMedium,
  displayLarge: { fontSize: 32, fontWeight: '700' as const, letterSpacing: -0.5 },
  headline: { fontSize: 22, fontWeight: '700' as const, letterSpacing: -0.3 },
  title: { fontSize: 18, fontWeight: '600' as const },
  titleSmall: { fontSize: 15, fontWeight: '600' as const },
  body: { fontSize: 14, fontWeight: '400' as const, lineHeight: 20 },
  bodyStrong: { fontSize: 14, fontWeight: '600' as const, lineHeight: 20 },
  caption: { fontSize: 12, fontWeight: '500' as const, letterSpacing: 0.2 },
  overline: { fontSize: 11, fontWeight: '700' as const, letterSpacing: 1.2 },
  statNumber: { fontSize: 30, fontWeight: '800' as const, letterSpacing: -0.5 },
  mono: { fontSize: 15, fontWeight: '700' as const, letterSpacing: 1.0 },
};
