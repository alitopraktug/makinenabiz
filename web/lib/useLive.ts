import { useEffect, useEffectEvent, useState } from "react";
import { API_URL, type LiveEvent } from "./api";

/** Bağlantı koptuğunda yeniden bağlanır; "ready" olayı verilerin yenilenmesi gerektiğini bildirir. */
export function useLive(token: string, onEvent: (event: LiveEvent) => void) {
  const [connected, setConnected] = useState(false);
  const handle = useEffectEvent(onEvent);

  useEffect(() => {
    let socket: WebSocket;
    let timer: ReturnType<typeof setTimeout>;
    let attempt = 0;
    let closed = false;

    function connect() {
      socket = new WebSocket(API_URL.replace(/^http/, "ws") + "/live");
      socket.onopen = () => socket.send(token);
      socket.onmessage = (message) => {
        const event = JSON.parse(message.data) as LiveEvent;
        if (event.type === "ready") {
          attempt = 0;
          setConnected(true);
        }
        handle(event);
      };
      socket.onclose = () => {
        setConnected(false);
        if (!closed) timer = setTimeout(connect, Math.min(1000 * 2 ** attempt++, 15000));
      };
    }
    connect();
    return () => {
      closed = true;
      clearTimeout(timer);
      socket.close();
    };
  }, [token]);

  return connected;
}
