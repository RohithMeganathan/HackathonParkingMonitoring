export type CameraConnectionStatus = 'online' | 'offline' | 'connecting' | 'error';

export interface Camera {
  id: string;
  name: string;
  location: string;
  status: CameraConnectionStatus;
  streamUrl?: string;
  lastFrameUrl?: string;
  lastSeenAt?: string;
}
