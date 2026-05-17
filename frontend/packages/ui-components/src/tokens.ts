export const MTS_COLOR = {
  ROJO: "#EF4444",
  NARANJA: "#F97316",
  AMARILLO: "#EAB308",
  VERDE: "#22C55E",
  AZUL: "#3B82F6",
  GRIS: "#9CA3AF",
} as const;

export type MTSLevel = keyof typeof MTS_COLOR;

export const EVIDENCE_COLOR = {
  E1: "#22C55E",
  E2: "#EAB308",
  E3: "#F97316",
  E4: "#EF4444",
} as const;

export type EvidenceGrade = keyof typeof EVIDENCE_COLOR;

export const BRAND = {
  PRIMARY: "#2563EB",
  PRIMARY_DARK: "#1D4ED8",
  PRIMARY_LIGHT: "#DBEAFE",
  SURFACE: "#FFFFFF",
  SURFACE_ALT: "#F8FAFC",
  TEXT_PRIMARY: "#0F172A",
  TEXT_SECONDARY: "#475569",
  TEXT_MUTED: "#94A3B8",
  BORDER: "#E2E8F0",
} as const;
