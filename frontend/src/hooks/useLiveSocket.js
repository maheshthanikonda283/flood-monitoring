import { useEffect, useRef, useState } from 'react';
import { isStandaloneRealtimeMode, api } from '../services/api';

export function useLiveSocket(onMessage) {
  const [connected, setConnected] = useState(false);
  const [streamMode, setStreamMode] = useState('connecting'); // websocket | live-poll | connecting
  const [lastEvent, setLastEvent] = useState(null);
  const callbackRef = useRef(onMessage);
  callbackRef.current = onMessage;

  useEffect(() => {
    let ws;
    let retryTimer;
    let pollTimer;
    let unmounted = false;
    let failCount = 0;

    const startPolling = () => {
      if (unmounted || pollTimer) return;
      setConnected(true);
      setStreamMode('live-poll');
      pollTimer = setInterval(async () => {
        try {
          await api.simulateTick();
          const evt = { event: 'live_poll_tick', data: { timestamp: new Date().toISOString() } };
          if (!unmounted) {
            setLastEvent(evt);
            if (callbackRef.current) callbackRef.current(evt);
          }
        } catch {
          // ignore transient poll error
        }
      }, 15000);
    };

    const connect = () => {
      const envWs = import.meta.env.VITE_WS_URL;
      const isLocal = window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1';

      if (!envWs && !isLocal) {
        // Static deployment (e.g. Vercel) without external WS URL -> use live Open-Meteo 15s stream
        startPolling();
        return;
      }

      const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
      const url = envWs || `${protocol}//${window.location.host}/ws/live`;

      ws = new WebSocket(url);
      ws.onopen = () => {
        if (!unmounted) {
          failCount = 0;
          setConnected(true);
          setStreamMode('websocket');
        }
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
          failCount += 1;
          if (failCount >= 2 || isStandaloneRealtimeMode()) {
            startPolling();
          } else {
            setConnected(false);
            setStreamMode('connecting');
            retryTimer = setTimeout(connect, 3000);
          }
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
      clearInterval(pollTimer);
      if (ws) ws.close();
    };
  }, []);

  return { connected, streamMode, lastEvent };
}
