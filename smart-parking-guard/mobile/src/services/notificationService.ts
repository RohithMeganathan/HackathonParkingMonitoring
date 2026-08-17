/**
 * Lightweight in-app alert notification service.
 *
 * INTEGRATION POINT: wire a push provider (Firebase Cloud Messaging /
 * Notifee) here for background/killed-state alerts. For the hackathon
 * demo, this drives the in-app banner + sound only, since the app is
 * expected to be foregrounded during the live demonstration.
 */
import { Platform } from 'react-native';

export type NotificationPayload = {
  title: string;
  message: string;
  alertId?: string;
};

type Listener = (payload: NotificationPayload) => void;

class NotificationServiceImpl {
  private listeners: Set<Listener> = new Set();
  private soundEnabled = true;
  private alertsEnabled = true;

  setSoundEnabled(enabled: boolean) {
    this.soundEnabled = enabled;
  }

  setAlertsEnabled(enabled: boolean) {
    this.alertsEnabled = enabled;
  }

  subscribe(listener: Listener): () => void {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  }

  notify(title: string, message: string, alertId?: string) {
    if (!this.alertsEnabled) return;
    this.listeners.forEach(l => l({ title, message, alertId }));
    if (this.soundEnabled) {
      this.playAlertSound();
    }
  }

  private playAlertSound() {
    // INTEGRATION POINT: hook react-native-sound / expo-av equivalent here.
    if (__DEV__) {
      console.log(`[notificationService] alert sound (${Platform.OS})`);
    }
  }
}

export const notificationService = new NotificationServiceImpl();
