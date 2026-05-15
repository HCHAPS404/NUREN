import { useEffect, useMemo, useState } from "react";

import { CrisisRoomMap, type PatientNode } from "@nuren/ui-components";

const SYNTHETIC_NODES: PatientNode[] = [
  { id: "1", token: "PAT-001", urgency_score: 92, mts_level: "ROJO", spo2: 87, heart_rate: 128, wait_minutes: 2, active_alert: true, bed_position: { x: 120, y: 120 } },
  { id: "2", token: "PAT-002", urgency_score: 74, mts_level: "NARANJA", spo2: 93, heart_rate: 104, wait_minutes: 18, active_alert: true, bed_position: { x: 320, y: 160 } },
  { id: "3", token: "PAT-003", urgency_score: 52, mts_level: "AMARILLO", spo2: 96, heart_rate: 88, wait_minutes: 44, active_alert: false, bed_position: { x: 520, y: 220 } },
  { id: "4", token: "PAT-004", urgency_score: 28, mts_level: "VERDE", spo2: 98, heart_rate: 72, wait_minutes: 78, active_alert: false, bed_position: { x: 220, y: 320 } },
];

export function App() {
  const [crisisMode, setCrisisMode] = useState(false);
  const [queue, setQueue] = useState<PatientNode[]>(SYNTHETIC_NODES);

  useEffect(() => {
    const base = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";
    fetch(`${base}/api/v1/triage/queue`)
      .then((r) => r.json())
      .then((items: Array<Partial<PatientNode>>) =>
        setQueue(
          items.map((it, idx) => ({
            id: String(idx + 1),
            token: it.token ?? `PAT-${idx}`,
            urgency_score: it.urgency_score ?? 0,
            mts_level: (it.mts_level ?? "VERDE") as PatientNode["mts_level"],
            spo2: it.spo2 ?? 97,
            heart_rate: it.heart_rate ?? 80,
            wait_minutes: it.wait_minutes ?? 0,
            active_alert: it.active_alert ?? false,
            bed_position: { x: 120 + ((idx % 4) * 200), y: 120 + (Math.floor(idx / 4) * 180) },
          })),
        ),
      )
      .catch(() => setQueue(SYNTHETIC_NODES));
  }, []);

  const sorted = useMemo(
    () => [...queue].sort((a, b) => b.urgency_score - a.urgency_score),
    [queue],
  );

  return (
    <div style={{ minHeight: "100vh", display: "grid", gridTemplateRows: "auto 1fr" }}>
      <header
        style={{
          padding: 16,
          background: "var(--color-trust)",
          color: "white",
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
        }}
      >
        <strong>NUREN · Triage Tablet</strong>
        <button
          onClick={() => setCrisisMode((c) => !c)}
          style={{
            padding: "10px 14px",
            background: crisisMode ? "var(--triage-red)" : "white",
            color: crisisMode ? "white" : "var(--color-trust)",
            border: "none",
            borderRadius: "var(--radius-sm)",
            fontWeight: 700,
          }}
        >
          {crisisMode ? "EXIT CRISIS ROOM" : "CRISIS ROOM MODE"}
        </button>
      </header>
      <main style={{ padding: 16 }}>
        {crisisMode ? (
          <CrisisRoomMap
            patients={queue}
            onPatientSelect={(t) => console.log("select", t)}
            width={900}
            height={520}
          />
        ) : (
          <table style={{ width: "100%", borderCollapse: "collapse" }}>
            <thead>
              <tr style={{ background: "var(--color-surface)" }}>
                <th style={{ textAlign: "left", padding: 12 }}>Score</th>
                <th style={{ textAlign: "left", padding: 12 }}>Token</th>
                <th style={{ textAlign: "left", padding: 12 }}>MTS</th>
                <th style={{ textAlign: "left", padding: 12 }}>Espera</th>
                <th style={{ textAlign: "left", padding: 12 }}>Vitales</th>
              </tr>
            </thead>
            <tbody>
              {sorted.map((p) => (
                <tr key={p.id} style={{ borderTop: "1px solid var(--color-border)" }}>
                  <td style={{ padding: 12, fontWeight: 700 }}>{p.urgency_score.toFixed(0)}</td>
                  <td style={{ padding: 12, fontFamily: "var(--font-mono)" }}>{p.token}</td>
                  <td style={{ padding: 12 }}>
                    <span
                      style={{
                        padding: "2px 8px",
                        borderRadius: 999,
                        color: "white",
                        background:
                          p.mts_level === "ROJO" ? "var(--triage-red)"
                          : p.mts_level === "NARANJA" ? "var(--triage-orange)"
                          : p.mts_level === "AMARILLO" ? "var(--triage-yellow)"
                          : p.mts_level === "VERDE" ? "var(--triage-green)"
                          : "var(--triage-blue)",
                      }}
                    >
                      {p.mts_level}
                    </span>
                  </td>
                  <td style={{ padding: 12 }}>{p.wait_minutes} min</td>
                  <td style={{ padding: 12 }}>
                    SpO₂ {p.spo2}% · FC {p.heart_rate}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </main>
    </div>
  );
}
