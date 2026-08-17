/**
 * Map backend payloads into mobile TypeScript shapes.
 * Backend IDs are integers; the app uses strings throughout navigation/React Query.
 */
import { resolveMediaUrl } from '@utils/mediaUrl';
import { AlertItem } from '@types/alert';

export const asStringId = (value: unknown): string => String(value);

export function normalizeAlert(alert: Record<string, unknown> | AlertItem): AlertItem {
  const raw = alert as Record<string, unknown>;
  return {
    id: asStringId(raw.id),
    plateNumber: String(raw.plateNumber ?? ''),
    status: (raw.status as AlertItem['status']) ?? 'active',
    zone: String(raw.zone ?? 'Reserved Parking'),
    cameraName: String(raw.cameraName ?? 'Primary Camera'),
    detectedAt: String(raw.detectedAt ?? new Date().toISOString()),
    lastSeenAt: raw.lastSeenAt ? String(raw.lastSeenAt) : undefined,
    sightingCount: Number(raw.sightingCount ?? 1),
    resolvedAt: raw.resolvedAt ? String(raw.resolvedAt) : undefined,
    vehicleConfidence: Number(raw.vehicleConfidence ?? 0),
    ocrConfidence: Number(raw.ocrConfidence ?? 0),
    violationsToday: Number(raw.violationsToday ?? 0),
    imageUrl: resolveMediaUrl(
      (raw.imageUrl as string | undefined) ?? (raw.image_url as string | undefined),
    ),
    plateImageUrl: resolveMediaUrl(
      (raw.plateImageUrl as string | undefined) ?? (raw.plate_image_url as string | undefined),
    ),
  };
}

export function normalizeVehicle<T extends { id: unknown }>(vehicle: T): T & { id: string } {
  return { ...vehicle, id: asStringId(vehicle.id) };
}

export function normalizeParkingZone<T extends Record<string, unknown>>(zone: T): T & {
  id: string;
  cameraId: string;
  cameraName: string;
} {
  const cameraId = String(zone.cameraId ?? zone.camera_id ?? 'primary');
  return {
    ...zone,
    id: asStringId(zone.id),
    cameraId,
    cameraName: String(zone.cameraName ?? zone.camera_name ?? 'Primary Camera'),
  };
}
