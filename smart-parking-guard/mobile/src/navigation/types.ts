import { NavigatorScreenParams } from '@react-navigation/native';

export type AuthStackParamList = {
  Login: undefined;
};

export type BottomTabParamList = {
  Home: undefined;
  Monitor: undefined;
  Alerts: undefined;
  Vehicles: undefined;
};

export type RootStackParamList = {
  Splash: undefined;
  Auth: NavigatorScreenParams<AuthStackParamList>;
  Main: NavigatorScreenParams<BottomTabParamList>;
  AlertDetails: { alertId: string };
  VehicleDetails: { vehicleId: string };
  VehicleRegistration: { vehicleId?: string } | undefined;
  ParkingZoneConfig: undefined;
  Settings: undefined;
};

declare global {
  // eslint-disable-next-line @typescript-eslint/no-namespace
  namespace ReactNavigation {
    interface RootParamList extends RootStackParamList {}
  }
}
