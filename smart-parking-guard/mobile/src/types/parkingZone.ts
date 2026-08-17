export interface ZonePoint {
  x: number;
  y: number;
}

export interface ParkingZone {
  id: string;
  name: string;
  cameraId: string;
  cameraName: string;
  polygon: ZonePoint[];
  createdAt: string;
  updatedAt: string;
}

export interface ParkingZoneInput {
  name: string;
  cameraId: string;
  polygon: ZonePoint[];
}
