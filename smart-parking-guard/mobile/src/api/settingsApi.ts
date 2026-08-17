import { axiosClient } from './axiosClient';

export interface AppSettings {
  appName: string;
  appEnv: string;
  cameraType: string;
  cameraUrl: string;
  cameraUsername: string;
  hasCameraPassword: boolean;
  vehicleConfidenceThreshold: number;
  ocrConfidenceThreshold: number;
  licensePlateConfidenceThreshold: number;
  detectionCooldownSeconds: number;
  liveMonitoringEnabled: boolean;
  liveIntervalSeconds: number;
}

export type AppSettingsUpdate = Partial<{
  cameraType: string;
  cameraUrl: string;
  cameraUsername: string;
  cameraPassword: string;
  vehicleConfidenceThreshold: number;
  ocrConfidenceThreshold: number;
  licensePlateConfidenceThreshold: number;
  detectionCooldownSeconds: number;
  liveMonitoringEnabled: boolean;
  liveIntervalSeconds: number;
}>;

export const settingsApi = {
  get: () => axiosClient.get<AppSettings>('/settings').then(r => r.data),
  update: (payload: AppSettingsUpdate) =>
    axiosClient.put<AppSettings>('/settings', payload).then(r => r.data),
};
