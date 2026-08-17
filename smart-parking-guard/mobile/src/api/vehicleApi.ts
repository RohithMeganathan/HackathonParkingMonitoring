import { axiosClient } from './axiosClient';
import { normalizeVehicle } from './mappers';
import { Vehicle, VehicleFormInput, VehicleDetectionHistoryItem } from '@types/vehicle';

export interface VehicleListParams {
  search?: string;
  status?: 'authorized' | 'unauthorized' | 'all';
  page?: number;
  pageSize?: number;
}

export interface VehicleCheckResult {
  plateNumber: string;
  authorized: boolean;
  known: boolean;
  reason: string;
  vehicle?: Vehicle | null;
}

export const vehicleApi = {
  list: (params?: VehicleListParams) =>
    axiosClient
      .get<{ items: Vehicle[]; total: number }>('/vehicles', { params })
      .then(r => ({
        ...r.data,
        items: r.data.items.map(normalizeVehicle),
      })),

  getById: (id: string) =>
    axiosClient.get<Vehicle>(`/vehicles/${id}`).then(r => normalizeVehicle(r.data)),

  getHistory: (id: string) =>
    axiosClient
      .get<VehicleDetectionHistoryItem[]>(`/vehicles/${id}/history`)
      .then(r => r.data),

  create: (payload: VehicleFormInput) =>
    axiosClient.post<Vehicle>('/vehicles', payload).then(r => normalizeVehicle(r.data)),

  update: (id: string, payload: Partial<VehicleFormInput>) =>
    axiosClient.put<Vehicle>(`/vehicles/${id}`, payload).then(r => normalizeVehicle(r.data)),

  authorize: (id: string) =>
    axiosClient.post<Vehicle>(`/vehicles/${id}/authorize`).then(r => normalizeVehicle(r.data)),

  deauthorize: (id: string) =>
    axiosClient
      .post<Vehicle>(`/vehicles/${id}/deauthorize`)
      .then(r => normalizeVehicle(r.data)),

  remove: (id: string) => axiosClient.delete(`/vehicles/${id}`).then(r => r.data),

  checkAuthorization: (plateNumber: string) =>
    axiosClient
      .post<VehicleCheckResult>('/vehicle/check', { plateNumber })
      .then(r => r.data),
};
