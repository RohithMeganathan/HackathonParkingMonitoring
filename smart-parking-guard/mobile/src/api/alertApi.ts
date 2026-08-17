import { axiosClient } from './axiosClient';
import { normalizeAlert } from './mappers';
import { AlertItem, AlertStatus } from '@types/alert';

export const alertApi = {
  list: (status?: AlertStatus) =>
    axiosClient
      .get('/alerts', { params: status ? { status } : undefined })
      .then(r => (r.data as Record<string, unknown>[]).map(normalizeAlert)),

  getById: (id: string) =>
    axiosClient.get(`/alerts/${id}`).then(r => normalizeAlert(r.data as Record<string, unknown>)),

  acknowledge: (id: string) =>
    axiosClient
      .post(`/alerts/${id}/acknowledge`)
      .then(r => normalizeAlert(r.data as Record<string, unknown>)),

  resolve: (id: string) =>
    axiosClient
      .post(`/alerts/${id}/resolve`)
      .then(r => normalizeAlert(r.data as Record<string, unknown>)),

  listDetections: () => axiosClient.get('/detections').then(r => r.data),
};
