import { useEffect, useMemo, useState } from "react";
import { CrisisRoomMap, type PatientNode } from "@nuren/ui-components";
import { useApiClient } from "@nuren/api-client/provider";
import { useAuth } from "@nuren/auth";

const SYNTHETIC_NODES: PatientNode[] = [
  { id: "1", token: "PAT-001", urgency_score: 92, mts_level: "ROJO", spo2: 87, heart_rate: 128, wait_minutes: 2, active_alert: true, bed_position: { x: 120, y: 120 } },
  { id: "2", token: "PAT-002", urgency_score: 74, mts_level: "NARANJA", spo2: 93, heart_rate: 104, wait_minutes: 18, active_alert: true, bed_position: { x: 320, y: 160 } },
  { id: "3", token: "PAT-003", urgency_score: 52, mts_level: "AMARILLO", spo2: 96, heart_rate: 88, wait_minutes: 44, active_alert: false, bed_position: { x: 520, y: 220 } },
  { id: "4", token: "PAT-004", urgency_score: 28, mts_level: "VERDE", spo2: 98, heart_rate: 72, wait_minutes: 78, active_alert: false, bed_position: { x: 220, y: 320 } },
];

export function App() {
  const api = useApiClient();
  const { session } = useAuth();
  const [crisisMode, setCrisisMode] = useState(false);
  const [queue, setQueue] = useState<PatientNode[]>(SYNTHETIC_NODES);

  useEffect(() => {
    api.triageQueue()
      .then((items) =>
        setQueue(
          items.map((it, idx) => ({
            id: String(idx + 1),
            token: it.patient_token ?? `PAT-${idx}`,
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
  }, [api]);

  const sorted = useMemo(
    () => [...queue].sort((a, b) => b.urgency_score - a.urgency_score),
    [queue],
  );

  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="app-header-left">
          <strong>NUREN · Triage Tablet</strong>
          {session && (
            <span style={{ fontSize: 12, opacity: 0.8, marginLeft: 12 }}>
              {session.role}
            </span>
          )}
        </div>
        <button
          className={`btn ${crisisMode ? "btn-danger" : "btn-outline"}`}
          onClick={() => setCrisisMode((c) => !c)}
        >
          {crisisMode ? "EXIT CRISIS ROOM" : "CRISIS ROOM MODE"}
        </button>
      </header>

      <main className="app-main">
        {crisisMode ? (
          <CrisisRoomMap
            patients={queue}
            onPatientSelect={(t) => console.log("select", t)}
            width={900}
            height={520}
          />
        ) : (
          <div className="card">
            <table className="table">
              <thead>
                <tr>
                  <th>Score</th>
                  <th>Token</th>
                  <th>MTS</th>
                  <th>Espera</th>
                  <th>Vitales</th>
                </tr>
              </thead>
              <tbody>
                {sorted.map((p) => (
                  <tr key={p.id}>
                    <td className="td-strong">{p.urgency_score.toFixed(0)}</td>
                    <td className="td-mono">{p.token}</td>
                    <td>
                      <span
                        className="badge"
                        style={{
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
                    <td>{p.wait_minutes} min</td>
                    <td>SpO₂ {p.spo2}% · FC {p.heart_rate}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </main>

      <style>{`
        .app-shell {
          min-height: 100vh;
          display: grid;
          grid-template-rows: auto 1fr;
          background: var(--color-surface-alt);
        }
        .app-header {
          padding: 14px 24px;
          background: var(--color-primary);
          color: white;
          display: flex;
          justify-content: space-between;
          align-items: center;
          box-shadow: var(--shadow-sm);
        }
        .app-header-left {
          display: flex;
          align-items: center;
        }
        .app-main {
          padding: 24px;
          overflow: auto;
        }
        .card {
          background: var(--color-surface);
          border-radius: var(--radius-md);
          box-shadow: var(--shadow-sm);
          border: 1px solid var(--color-border);
          overflow: hidden;
        }
        .table {
          width: 100%;
          border-collapse: collapse;
        }
        .table th {
          text-align: left;
          padding: 12px 16px;
          background: var(--color-surface-alt);
          font-size: 12px;
          text-transform: uppercase;
          letter-spacing: 0.5px;
          color: var(--color-text-secondary);
          border-bottom: 2px solid var(--color-border);
        }
        .table td {
          padding: 12px 16px;
          border-bottom: 1px solid var(--color-border-light);
        }
        .table tbody tr:hover {
          background: var(--color-surface-hover);
        }
        .td-strong { font-weight: 700; font-size: 16px; }
        .td-mono { font-family: var(--font-mono); font-size: 13px; }
        .badge {
          display: inline-block;
          padding: 2px 10px;
          border-radius: 999px;
          color: white;
          font-size: 12px;
          font-weight: 600;
        }
        .btn {
          padding: 8px 16px;
          border-radius: var(--radius-sm);
          font-weight: 600;
          font-size: 13px;
          cursor: pointer;
          border: none;
          transition: var(--transition-fast);
        }
        .btn-outline {
          background: rgba(255,255,255,0.15);
          color: white;
          border: 1px solid rgba(255,255,255,0.3);
        }
        .btn-outline:hover { background: rgba(255,255,255,0.25); }
        .btn-danger {
          background: var(--triage-red);
          color: white;
        }
      `}</style>
    </div>
  );
}
