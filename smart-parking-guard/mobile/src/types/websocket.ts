import { AlertStatus } from './alert';
import { CameraConnectionStatus } from './camera';

export type WSEventType =
  | 'vehicle_detected'
  | 'authorized_vehicle'
  | 'unauthorized_vehicle'
  | 'frame_update'
  | 'camera_status'
  | 'system_status'
  | 'alert_status_changed'
  | 'alert_updated';

export interface WSBoundingBox {
  x: number;
  y: number;
  width: number;
  height: number;
}

export interface WSVehicleEventPayload {
  event: 'vehicle_detected' | 'authorized_vehicle' | 'unauthorized_vehicle';
  plateNumber: string;
  ownerName?: string;
  vehicleType?: string;
  vehicleConfidence?: number;
  confidence: number; // OCR confidence, per spec payload
  zone: string;
  cameraName?: string;
  timestamp: string;
  imageUrl?: string;
  plateImageUrl?: string;
  alertId?: string;
  authorized?: boolean;
  boundingBox?: {
    vehicle?: WSBoundingBox;
    plate?: WSBoundingBox;
  };
  zonePolygon?: Array<{ x: number; y: number }>;
  frameWidth?: number;
  frameHeight?: number;
}

export interface WSFrameUpdatePayload {
  event: 'frame_update';
  imageUrl: string;
  frameWidth: number;
  frameHeight: number;
  vehicleDetected: boolean;
  timestamp: string;
}

export interface WSCameraStatusPayload {
  event: 'camera_status';
  cameraId: string;
  status: CameraConnectionStatus;
  timestamp: string;
}

export interface WSSystemStatusPayload {
  event: 'system_status';
  online: boolean;
  timestamp: string;
}

export interface WSAlertStatusPayload {
  event: 'alert_status_changed';
  alertId: string;
  status: AlertStatus;
  timestamp: string;
}

export interface WSAlertUpdatedPayload {
  event: 'alert_updated';
  alertId: string;
  plateNumber: string;
  status: AlertStatus;
  sightingCount: number;
  lastSeenAt: string;
  timestamp: string;
  imageUrl?: string;
  plateImageUrl?: string;
}

export type WSMessage =
  | WSVehicleEventPayload
  | WSFrameUpdatePayload
  | WSCameraStatusPayload
  | WSSystemStatusPayload
  | WSAlertStatusPayload
  | WSAlertUpdatedPayload;
