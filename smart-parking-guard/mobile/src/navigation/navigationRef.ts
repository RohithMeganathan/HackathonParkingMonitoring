import { NavigationContainerRef } from '@react-navigation/native';
import { createRef } from 'react';
import { RootStackParamList } from './types';

export const navigationRef = createRef<NavigationContainerRef<RootStackParamList>>();

export function navigate<Name extends keyof RootStackParamList>(
  name: Name,
  params?: RootStackParamList[Name],
) {
  if (navigationRef.current?.isReady()) {
    // @ts-expect-error — generic navigate overload
    navigationRef.current.navigate(name, params);
  }
}
