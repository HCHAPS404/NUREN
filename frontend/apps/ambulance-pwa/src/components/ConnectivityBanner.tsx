import { useEffect, useState } from "react";

type Mode = "cloud" | "edge" | "offline";

export function ConnectivityBanner() {
  const [mode, setMode] = useState<Mode>(() => (navigator.onLine ? "cloud" : "offline"));

  useEffect(() => {
    const update = () => setMode(navigator.onLine ? "cloud" : "offline");
    window.addEventListener("online", update);
    window.addEventListener("offline", update);
    return () => {
      window.removeEventListener("online", update);
      window.removeEventListener("offline", update);
    };
  }, []);

  const label =
    mode === "cloud"
      ? "● CLOUD — Coordinator + Lobster Trap conectados"
      : mode === "edge"
      ? "◐ EDGE MODE — Análisis local (ONNX) activo, sync diferido"
      : "○ SIN SEÑAL — Datos almacenados localmente, sync pendiente";
  return <div className={`connectivity-banner ${mode}`}>{label}</div>;
}
