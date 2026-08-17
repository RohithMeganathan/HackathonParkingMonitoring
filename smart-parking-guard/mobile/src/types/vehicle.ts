export type VehicleType = 'car' | 'suv' | 'van' | 'truck' | 'bike' | 'other';

export interface Vehicle {
  id: string;
  plateNumber: string;
  ownerName: string;
  employeeId: string;
  department: string;
  vehicleType: VehicleType;
  authorized: boolean;
  imageUrl?: string;
  createdAt: string;
  updatedAt: string;
}

export interface VehicleFormInput {
  plateNumber: string;
  ownerName: string;
  employeeId: string;
  department: string;
  vehicleType: VehicleType;
  authorized: boolean;
}

export interface VehicleDetectionHistoryItem {
  id: string;
  timestamp: string;
  authorized: boolean;
  zone: string;
  confidence: number;
  imageUrl?: string;
  status?: string;
}
