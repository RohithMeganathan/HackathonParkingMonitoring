import React from 'react';
import { createBottomTabNavigator } from '@react-navigation/bottom-tabs';
import Icon from 'react-native-vector-icons/MaterialCommunityIcons';
import { BottomTabParamList } from './types';
import { colors } from '@theme/index';
import { DashboardScreen } from '@screens/DashboardScreen/DashboardScreen';
import { LiveMonitoringScreen } from '@screens/LiveMonitoringScreen/LiveMonitoringScreen';
import { AlertsScreen } from '@screens/AlertsScreen/AlertsScreen';
import { VehicleHistoryScreen } from '@screens/VehicleHistoryScreen/VehicleHistoryScreen';
import { useAlerts } from '@hooks/useAlerts';

const Tab = createBottomTabNavigator<BottomTabParamList>();

const iconMap: Record<keyof BottomTabParamList, string> = {
  Home: 'view-dashboard-outline',
  Monitor: 'cctv',
  Alerts: 'bell-alert-outline',
  Vehicles: 'car-multiple',
};

export const BottomTabNavigator: React.FC = () => {
  const { activeAlerts } = useAlerts();
  const activeCount = activeAlerts.length;

  return (
    <Tab.Navigator
      screenOptions={({ route }) => ({
        headerShown: false,
        tabBarActiveTintColor: colors.primaryText,
        tabBarInactiveTintColor: colors.textTertiary,
        tabBarStyle: {
          backgroundColor: colors.surface,
          borderTopColor: colors.border,
          borderTopWidth: 1,
          height: 62,
          paddingBottom: 8,
          paddingTop: 6,
        },
        tabBarLabelStyle: { fontSize: 11, fontWeight: '600' },
        tabBarIcon: ({ color, size }) => (
          <Icon name={iconMap[route.name as keyof BottomTabParamList]} color={color} size={size ?? 22} />
        ),
        tabBarBadge:
          route.name === 'Alerts' && activeCount > 0 ? activeCount : undefined,
        tabBarBadgeStyle: { backgroundColor: colors.danger, color: '#fff' },
      })}
    >
      <Tab.Screen name="Home" component={DashboardScreen} />
      <Tab.Screen name="Monitor" component={LiveMonitoringScreen} />
      <Tab.Screen name="Alerts" component={AlertsScreen} />
      <Tab.Screen name="Vehicles" component={VehicleHistoryScreen} />
    </Tab.Navigator>
  );
};
