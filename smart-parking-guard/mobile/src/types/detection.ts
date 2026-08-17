export interface Detection {
  id: string;
  plateNumber: string;
  ownerName?: string;
  vehicleType: string;
  vehicleConfidence: number;
  ocrConfidence: number;
  zone: string;
  authorized: boolean;
  cameraName: string;
  imageUrl?: string;
  plateImageUrl?: string;
  timestamp: string;
  boundingBox?: {
    vehicle?: { x: number; y: number; width: number; height: number };
    plate?: { x: number; y: number; width: number; height: number };
  };
  zonePolygon?: Array<{ x: number; y: number }>;
}
