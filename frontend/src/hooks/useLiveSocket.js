import { useEffect, useRef, useState } from 'react';

export function useLiveSocket(onMessage) {
  const [connected, setConnected] = useState(false);
  const [lastEvent, setLastEvent] = useState(null);
  const callbackRef = useRef(onMessage);
  callbackRef.current = onMessage;

  useEffect(() => {
    let ws;
    let retryTimer;
    let unmounted = false;

    const connect = () => {
      const envWs = import.meta.env.VITE_WS_URL;
      const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
      const url = envWs || `${protocol}//${window.location.host}/ws/live`;

      ws = new WebSocket(url);
      ws.onopen = () => {
        if (!unmounted) setConnected(true);
      };
      ws.onmessage = (evt) => {
        try {
          const parsed = JSON.parse(evt.data);
          setLastEvent(parsed);
          if (callbackRef.current) callbackRef.current(parsed);
        } catch {
          // ignore malformed messages
        }
      };
      ws.onclose = () => {
        if (!unmounted) {
          setConnected(false);
          retryTimer = setTimeout(connect, 4000);
        }
      };
      ws.onerror = () => {
        ws.close();
      };
    };

    connect();
    return () => {
      unmounted = true;
      clearTimeout(retryTimer);
      if (ws) ws.close();
    };
  }, []);

  return { connected, lastEvent };
}
