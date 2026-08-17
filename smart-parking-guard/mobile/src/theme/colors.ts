/**
 * Smart Parking Guard — Security Dashboard Color System
 * Semantic, restrained palette. Green/Red/Amber are reserved
 * exclusively for status meaning — never used decoratively.
 */

export const colors = {
  background: '#0B0F14',
  surface: '#121821',
  surfaceElevated: '#1A2230',
  surfaceCard: '#161D28',
  border: '#232C3A',
  borderSubtle: '#1C2430',

  primary: '#2F6FED',
  primaryMuted: '#1E3A66',
  primaryText: '#7FA8F5',

  textPrimary: '#F3F6FA',
  textSecondary: '#9AA7B8',
  textTertiary: '#5E6B7D',
  textInverse: '#0B0F14',

  success: '#22C55E',
  successMuted: '#123B26',
  successText: '#4ADE80',

  danger: '#EF4444',
  dangerMuted: '#3B1518',
  dangerText: '#F87171',

  warning: '#F59E0B',
  warningMuted: '#3A2A0C',
  warningText: '#FBBF24',

  info: '#38BDF8',
  infoMuted: '#123245',

  overlay: 'rgba(4,7,10,0.72)',
  scrim: 'rgba(4,7,10,0.45)',
  divider: 'rgba(255,255,255,0.08)',

  boxVehicle: '#38BDF8',
  boxPlate: '#FBBF24',
  boxZone: 'rgba(239,68,68,0.9)',
  boxZoneFill: 'rgba(239,68,68,0.12)',
} as const;

export type AppColors = typeof colors;
