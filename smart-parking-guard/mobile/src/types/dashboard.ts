import { Detection } from './detection';
import { AlertItem } from './alert';
import { CameraConnectionStatus } from './camera';

export interface RepeatOffender {
  plateNumber: string;
  violations: number;
  ownerName?: string | null;
  lastSeenAt?: string | null;
  imageUrl?: string | null;
}

export interface DashboardSummary {
  systemOnline: boolean;
  cameraStatus: CameraConnectionStatus;
  vehiclesToday: number;
  authorizedToday: number;
  unauthorizedToday: number;
  activeAlerts: number;
  repeatOffenders: RepeatOffender[];
  latestAlert: AlertItem | null;
  latestDetection: Detection | null;
}
