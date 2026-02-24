"use client";

import { useEffect, useRef, useState, useCallback } from "react";

const WS_URL = process.env.NEXT_PUBLIC_WS_URL || "ws://localhost:8000";

interface WSMessage {
  type: string;
  [key: string]: unknown;
}

export function useWebSocket(channel: string = "dashboard") {
  const ws = useRef<WebSocket | null>(null);
  const [connected, setConnected] = useState(false);
  const [lastMessage, setLastMessage] = useState<WSMessage | null>(null);
  const reconnectTimeout = useRef<NodeJS.Timeout>(undefined);

  const connect = useCallback(() => {
    try {
      const socket = new WebSocket(`${WS_URL}/ws/${channel}`);

      socket.onopen = () => {
        setConnected(true);
      };

      socket.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          setLastMessage(data);
        } catch {
          // Ignore non-JSON messages
        }
      };

      socket.onclose = () => {
        setConnected(false);
        // Reconnect after 3 seconds
        reconnectTimeout.current = setTimeout(connect, 3000);
      };

      socket.onerror = () => {
        socket.close();
      };

      ws.current = socket;
    } catch {
      reconnectTimeout.current = setTimeout(connect, 3000);
    }
  }, [channel]);

  useEffect(() => {
    connect();
    return () => {
      if (reconnectTimeout.current) clearTimeout(reconnectTimeout.current);
      ws.current?.close();
    };
  }, [connect]);

  return { connected, lastMessage };
}
