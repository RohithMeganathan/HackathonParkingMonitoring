import { axiosClient } from './axiosClient';
import { normalizeParkingZone } from './mappers';
import { ParkingZone, ParkingZoneInput } from '@types/parkingZone';

type BackendParkingZone = ParkingZone & {
  cameraId?: string | null;
  cameraName?: string;
};

export const parkingZoneApi = {
  list: () =>
    axiosClient
      .get<BackendParkingZone[]>('/parking-zones')
      .then(r => r.data.map(normalizeParkingZone)),

  create: (payload: ParkingZoneInput) =>
    axiosClient
      .post<BackendParkingZone>('/parking-zones', {
        name: payload.name,
        cameraId: payload.cameraId || null,
        polygon: payload.polygon,
        active: true,
      })
      .then(r => normalizeParkingZone(r.data)),

  update: (id: string, payload: Partial<ParkingZoneInput>) =>
    axiosClient
      .put<BackendParkingZone>(`/parking-zones/${id}`, {
        ...(payload.name !== undefined ? { name: payload.name } : {}),
        ...(payload.cameraId !== undefined ? { cameraId: payload.cameraId } : {}),
        ...(payload.polygon !== undefined ? { polygon: payload.polygon } : {}),
      })
      .then(r => normalizeParkingZone(r.data)),

  remove: (id: string) => axiosClient.delete(`/parking-zones/${id}`).then(r => r.data),
};
