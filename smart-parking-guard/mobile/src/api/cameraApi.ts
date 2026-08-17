import { axiosClient } from './axiosClient';
import { Camera } from '@types/camera';

export interface CameraTestResult {
  success: boolean;
  status: string;
  message: string;
  frameCaptured?: boolean;
  frameWidth?: number;
  frameHeight?: number;
  cameraType?: string;
}

export const cameraApi = {
  getStatus: () => axiosClient.get<Camera[]>('/camera/status').then(r => r.data),

  testConnection: (cameraId: string) =>
    axiosClient
      .post<CameraTestResult>(`/camera/test`, { cameraId })
      .then(r => r.data),
};
