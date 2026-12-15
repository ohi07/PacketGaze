import { useState, useEffect } from "react";
import type { Batch } from "../types/telemetry";
export function useStream() {
  const [data, setData] = useState<Batch[]>([]),
    [online, set] = useState(false);
  useEffect(() => {
    let socket: WebSocket,
      timer: number,
      closed = false,
      i = 0;
    const ring: Batch[] = [];
    function connect() {
      socket = new WebSocket(
        (location.protocol === "https:" ? "wss://" : "ws://") +
          location.host +
          "/ws/telemetry",
      );
      socket.onopen = () => set(true);
      socket.onmessage = (e) => {
        const batch: Batch = JSON.parse(e.data);
        if (ring.length && ring[0].model !== batch.model) {
          ring.length = 0;
          i = 0;
        }
        ring[i] = batch;
        i = (i + 1) % 500;
        setData(ring.slice(i).concat(ring.slice(0, i)));
      };
      socket.onclose = () => {
        set(false);
        if (!closed) timer = window.setTimeout(connect, 1500);
      };
    }
    fetch("/session")
      .then((r) => {
        if (!closed && r.ok) connect();
      })
      .catch(() => {
        if (!closed) connect();
      });
    return () => {
      closed = true;
      clearTimeout(timer);
      socket?.close();
    };
  }, []);
  return { data, online };
}
