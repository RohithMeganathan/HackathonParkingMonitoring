import React from 'react';
import { NavigationContainer, DarkTheme } from '@react-navigation/native';
import { createNativeStackNavigator } from '@react-navigation/native-stack';
import { RootStackParamList } from './types';
import { navigationRef } from './navigationRef';
import { colors } from '@theme/index';
import { useAuth } from '@context/AuthContext';
import { AlertBanner } from '@components/AlertBanner';

import { SplashScreen } from '@screens/SplashScreen/SplashScreen';
import { AuthNavigator } from './AuthNavigator';
import { BottomTabNavigator } from './BottomTabNavigator';
import { AlertDetailsScreen } from '@screens/AlertDetailsScreen/AlertDetailsScreen';
import { VehicleDetailsScreen } from '@screens/VehicleDetailsScreen/VehicleDetailsScreen';
import { VehicleRegistrationScreen } from '@screens/VehicleRegistrationScreen/VehicleRegistrationScreen';
import { ParkingZoneScreen } from '@screens/ParkingZoneScreen/ParkingZoneScreen';
import { SettingsScreen } from '@screens/SettingsScreen/SettingsScreen';

const Stack = createNativeStackNavigator<RootStackParamList>();

const navTheme = {
  ...DarkTheme,
  colors: {
    ...DarkTheme.colors,
    background: colors.background,
    card: colors.surface,
    border: colors.border,
    primary: colors.primary,
    text: colors.textPrimary,
  },
};

export const AppNavigator: React.FC = () => {
  const { isBootstrapping, isAuthenticated } = useAuth();

  return (
    <NavigationContainer theme={navTheme} ref={navigationRef}>
      <Stack.Navigator screenOptions={{ headerShown: false }}>
        {isBootstrapping ? (
          <Stack.Screen name="Splash" component={SplashScreen} />
        ) : !isAuthenticated ? (
          <Stack.Screen name="Auth" component={AuthNavigator} />
        ) : (
          <>
            <Stack.Screen name="Main" component={BottomTabNavigator} />
            <Stack.Screen
              name="AlertDetails"
              component={AlertDetailsScreen}
              options={{ headerShown: true, headerTitle: 'Alert Evidence', headerStyle: { backgroundColor: colors.surface }, headerTintColor: colors.textPrimary }}
            />
            <Stack.Screen
              name="VehicleDetails"
              component={VehicleDetailsScreen}
              options={{ headerShown: true, headerTitle: 'Vehicle Details', headerStyle: { backgroundColor: colors.surface }, headerTintColor: colors.textPrimary }}
            />
            <Stack.Screen
              name="VehicleRegistration"
              component={VehicleRegistrationScreen}
              options={{ headerShown: true, headerTitle: 'Register Vehicle', headerStyle: { backgroundColor: colors.surface }, headerTintColor: colors.textPrimary }}
            />
            <Stack.Screen
              name="ParkingZoneConfig"
              component={ParkingZoneScreen}
              options={{ headerShown: true, headerTitle: 'Parking Zone Configuration', headerStyle: { backgroundColor: colors.surface }, headerTintColor: colors.textPrimary }}
            />
            <Stack.Screen
              name="Settings"
              component={SettingsScreen}
              options={{ headerShown: true, headerTitle: 'Settings', headerStyle: { backgroundColor: colors.surface }, headerTintColor: colors.textPrimary }}
            />
          </>
        )}
      </Stack.Navigator>
      {isAuthenticated && <AlertBanner />}
    </NavigationContainer>
  );
};
