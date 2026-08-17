export type AlertStatus = 'active' | 'acknowledged' | 'resolved';

export interface AlertItem {
  id: string;
  plateNumber: string;
  status: AlertStatus;
  zone: string;
  cameraName: string;
  detectedAt: string;
  lastSeenAt?: string;
  sightingCount?: number;
  resolvedAt?: string;
  vehicleConfidence: number;
  ocrConfidence: number;
  violationsToday: number;
  imageUrl?: string;
  plateImageUrl?: string;
}
