import type { CSSProperties } from "react";

export interface GamificationBadgeProps {
  id: string;
  label: string;
  earnedAt?: string;
  variant?: "default" | "highlight";
}

export function GamificationBadge({ id, label, earnedAt, variant = "default" }: GamificationBadgeProps) {
  const style: CSSProperties = {
    display: "inline-flex",
    flexDirection: "column",
    alignItems: "flex-start",
    padding: "8px 12px",
    borderRadius: "var(--radius-sm)",
    border: "1px solid var(--color-border)",
    background: variant === "highlight" ? "var(--color-primary)" : "white",
    color: variant === "highlight" ? "white" : "var(--color-text-primary)",
    fontSize: 12,
    gap: 2,
  };
  return (
    <span style={style} title={id}>
      <span style={{ fontWeight: 700 }}>{label}</span>
      {earnedAt && (
        <span style={{ fontSize: 10, opacity: 0.7 }}>
          earned {new Date(earnedAt).toLocaleDateString()}
        </span>
      )}
    </span>
  );
}
