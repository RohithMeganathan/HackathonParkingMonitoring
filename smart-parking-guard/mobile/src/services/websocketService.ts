/**
 * Reusable WebSocket service for the live detection feed (/ws/live).
 *
 * Responsibilities:
 * - Connect / disconnect lifecycle tied to auth state.
 * - Automatic reconnection with exponential backoff.
 * - Typed pub/sub so screens (Dashboard, Live Monitoring, Alerts)
 *   can subscribe independently without prop drilling.
 * - Exposes a coarse `connectionState` for UI status indicators.
 */
import { ENV } from '@config/env';
import { WSMessage, WSEventType } from '@types/websocket';

export type WSConnectionState = 'idle' | 'connecting' | 'open' | 'closed' | 'error';

type EventHandler = (msg: WSMessage) => void;
type StateHandler = (state: WSConnectionState) => void;

const MAX_BACKOFF_MS = 30000;
const BASE_BACKOFF_MS = 1000;

class WebSocketServiceImpl {
  private socket: WebSocket | null = null;
  private token: string | null = null;
  private state: WSConnectionState = 'idle';
  private reconnectAttempts = 0;
  private reconnectTimer: ReturnType<typeof setTimeout> | null = null;
  private manuallyClosed = false;

  private eventListeners: Map<WSEventType, Set<EventHandler>> = new Map();
  private stateListeners: Set<StateHandler> = new Set();

  connect(token?: string | null) {
    this.token = token ?? this.token;
    this.manuallyClosed = false;
    this.openSocket();
  }

  disconnect() {
    this.manuallyClosed = true;
    if (this.reconnectTimer) {
      clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }
    this.socket?.close();
    this.socket = null;
    this.setState('closed');
  }

  getState(): WSConnectionState {
    return this.state;
  }

  onEvent(type: WSEventType, handler: EventHandler): () => void {
    if (!this.eventListeners.has(type)) {
      this.eventListeners.set(type, new Set());
    }
    this.eventListeners.get(type)!.add(handler);
    return () => this.eventListeners.get(type)?.delete(handler);
  }

  onStateChange(handler: StateHandler): () => void {
    this.stateListeners.add(handler);
    return () => this.stateListeners.delete(handler);
  }

  private openSocket() {
    this.setState('connecting');

    const url = this.token ? `${ENV.WS_URL}?token=${encodeURIComponent(this.token)}` : ENV.WS_URL;

    try {
      this.socket = new WebSocket(url);
    } catch (err) {
      this.setState('error');
      this.scheduleReconnect();
      return;
    }

    this.socket.onopen = () => {
      this.reconnectAttempts = 0;
      this.setState('open');
    };

    this.socket.onmessage = event => {
      try {
        const data: WSMessage = JSON.parse(event.data);
        const handlers = this.eventListeners.get(data.event);
        handlers?.forEach(h => h(data));
      } catch (err) {
        if (__DEV__) console.warn('[websocketService] malformed message', err);
      }
    };

    this.socket.onerror = () => {
      this.setState('error');
    };

    this.socket.onclose = () => {
      this.setState('closed');
      if (!this.manuallyClosed) {
        this.scheduleReconnect();
      }
    };
  }

  private scheduleReconnect() {
    if (this.reconnectTimer) return;
    const delay = Math.min(BASE_BACKOFF_MS * 2 ** this.reconnectAttempts, MAX_BACKOFF_MS);
    this.reconnectAttempts += 1;
    this.reconnectTimer = setTimeout(() => {
      this.reconnectTimer = null;
      if (!this.manuallyClosed) {
        this.openSocket();
      }
    }, delay);
  }

  private setState(state: WSConnectionState) {
    this.state = state;
    this.stateListeners.forEach(l => l(state));
  }
}

export const websocketService = new WebSocketServiceImpl();
