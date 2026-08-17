/**
 * Environment configuration.
 * Backed by react-native-config (.env file at project root).
 * NEVER hardcode API URLs, tokens, or camera credentials here.
 *
 * Copy .env.example to .env and set real values before running the app.
 *
 * Android emulator → host machine: 10.0.2.2
 * iOS simulator → localhost
 * Physical device → your LAN IP
 */
import Config from 'react-native-config';
import { Platform } from 'react-native';

const androidHost = '10.0.2.2';
const defaultHost = Platform.OS === 'android' ? androidHost : 'localhost';
const defaultPort = '8011';

const required = (key: string, fallback: string): string => {
  const value = Config[key];
  if (!value) {
    console.warn(`[env] Missing ${key} in .env — using fallback for local dev only.`);
    return fallback;
  }
  return value;
};

export const ENV = {
  API_BASE_URL: required('API_BASE_URL', `http://${defaultHost}:${defaultPort}/api`),
  WS_URL: required('WS_URL', `ws://${defaultHost}:${defaultPort}/ws/live`),
};
