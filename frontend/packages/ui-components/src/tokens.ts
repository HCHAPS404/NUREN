export const MTS_COLOR = {
  ROJO: "#E63946",
  NARANJA: "#F4A261",
  AMARILLO: "#E9C46A",
  VERDE: "#2A9D8F",
  AZUL: "#6B9AC4",
  GRIS: "#9CA3AF",
} as const;

export type MTSLevel = keyof typeof MTS_COLOR;

export const EVIDENCE_COLOR = {
  E1: "#2A9D8F",
  E2: "#E9C46A",
  E3: "#F4A261",
  E4: "#E63946",
} as const;
