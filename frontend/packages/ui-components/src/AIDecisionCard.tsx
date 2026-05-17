import type { CSSProperties } from "react";
import { EVIDENCE_COLOR } from "./tokens";

export type EvidenceGrade = "E1" | "E2" | "E3" | "E4";

export interface AIDecisionCardProps {
  agent: string;
  suggestion: string;
  grade: EvidenceGrade;
  supporting_sources?: string[];
  onValidate?: () => void;
  onReject?: () => void;
  onAdjust?: () => void;
  blocked?: boolean;
}

export function AIDecisionCard({
  agent,
  suggestion,
  grade,
  supporting_sources = [],
  onValidate,
  onReject,
  onAdjust,
  blocked,
}: AIDecisionCardProps) {
  const wrapper: CSSProperties = {
    padding: "var(--space-4)",
    background: "var(--color-surface)",
    borderRadius: "var(--radius-md)",
    boxShadow: "var(--shadow-sm)",
    display: "grid",
    gap: "var(--space-3)",
    border: blocked ? `2px solid ${EVIDENCE_COLOR.E4}` : `1px solid var(--color-border)`,
  };
  const gradeBadge: CSSProperties = {
    background: EVIDENCE_COLOR[grade],
    color: "white",
    fontWeight: 700,
    fontSize: 12,
    padding: "2px 8px",
    borderRadius: 999,
    letterSpacing: 1,
  };
  const buttonRow: CSSProperties = {
    display: "flex",
    gap: "var(--space-2)",
    flexWrap: "wrap",
  };
  const buttonStyle: CSSProperties = {
    padding: "10px 14px",
    borderRadius: "var(--radius-sm)",
    border: "1px solid var(--color-border)",
    background: "white",
    cursor: "pointer",
    minHeight: "var(--touch-min)",
  };

  return (
    <div style={wrapper}>
      <div style={{ display: "flex", alignItems: "center", gap: "var(--space-2)" }}>
        <span style={{ fontWeight: 700 }}>{agent}</span>
        <span style={gradeBadge}>{grade}</span>
        {blocked && (
          <span
            style={{
              fontSize: 12,
              fontWeight: 700,
              color: EVIDENCE_COLOR.E4,
              textTransform: "uppercase",
            }}
          >
            blocked · E4 contradiction
          </span>
        )}
      </div>
      <div style={{ lineHeight: 1.5 }}>{suggestion}</div>
      {supporting_sources.length > 0 && (
        <div style={{ fontSize: 12, color: "var(--color-text-muted)" }}>
          Sources: {supporting_sources.join(" · ")}
        </div>
      )}
      <div style={buttonRow}>
        <button style={{ ...buttonStyle, background: "var(--color-primary)", color: "white", border: "none" }} onClick={onValidate} disabled={blocked}>
          Validate
        </button>
        <button style={buttonStyle} onClick={onAdjust} disabled={blocked}>
          Adjust
        </button>
        <button style={{ ...buttonStyle, color: "var(--triage-red)" }} onClick={onReject}>
          Reject
        </button>
      </div>
    </div>
  );
}
