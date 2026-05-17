import type { CSSProperties } from "react";
import { MTS_COLOR } from "./tokens";

export interface StoryMoment {
  timestamp: string;
  severity_level: "low" | "moderate" | "high" | "critical";
  description_clinical: string;
  description_family: string;
  biomarkers?: Record<string, number>;
  action?: string;
  source?: string;
}

interface Props {
  moments: StoryMoment[];
  mode: "clinical" | "family";
}

const SEVERITY_COLOR: Record<StoryMoment["severity_level"], string> = {
  low: MTS_COLOR.VERDE,
  moderate: MTS_COLOR.AMARILLO,
  high: MTS_COLOR.NARANJA,
  critical: MTS_COLOR.ROJO,
};

const cardStyle: CSSProperties = {
  display: "flex",
  flexDirection: "column",
  gap: "var(--space-2)",
  padding: "var(--space-4)",
  borderRadius: "var(--radius-md)",
  background: "var(--color-surface)",
  boxShadow: "var(--shadow-sm)",
  borderLeft: "4px solid transparent",
};

export function PatientStory({ moments, mode }: Props) {
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "var(--space-3)" }}>
      {moments.map((m) => (
        <div
          key={m.timestamp}
          style={{
            ...cardStyle,
            borderLeftColor: SEVERITY_COLOR[m.severity_level],
          }}
        >
          <div
            style={{
              fontSize: 12,
              color: "var(--color-text-muted)",
              fontFamily: "var(--font-mono)",
            }}
          >
            {new Date(m.timestamp).toLocaleString()}
          </div>
          <div style={{ fontWeight: 600 }}>
            {mode === "clinical" ? m.description_clinical : m.description_family}
          </div>
          {mode === "clinical" && m.biomarkers && (
            <div style={{ fontSize: 13, color: "var(--color-text-secondary)" }}>
              {Object.entries(m.biomarkers)
                .map(([k, v]) => `${k}: ${v}`)
                .join(" · ")}
            </div>
          )}
          {m.action && (
            <div style={{ fontSize: 13, color: "var(--color-primary)" }}>
              ► {m.action}
            </div>
          )}
          {mode === "clinical" && m.source && (
            <div style={{ fontSize: 11, color: "var(--color-text-muted)" }}>
              source: {m.source}
            </div>
          )}
        </div>
      ))}
    </div>
  );
}
