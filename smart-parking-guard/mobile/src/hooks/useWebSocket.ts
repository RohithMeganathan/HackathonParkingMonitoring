import { useEffect, useState } from 'react';
import { websocketService, WSConnectionState } from '@services/websocketService';
import { WSEventType, WSMessage } from '@types/websocket';

/** Exposes live connection state for status indicators (e.g. Live Monitoring header). */
export const useWebSocketState = (): WSConnectionState => {
  const [state, setState] = useState<WSConnectionState>(websocketService.getState());

  useEffect(() => websocketService.onStateChange(setState), []);

  return state;
};

/** Subscribe to a single WS event type inside a component. */
export const useWebSocketEvent = (type: WSEventType, handler: (msg: WSMessage) => void) => {
  useEffect(() => websocketService.onEvent(type, handler), [type, handler]);
};
