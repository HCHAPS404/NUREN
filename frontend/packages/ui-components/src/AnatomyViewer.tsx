import type { CSSProperties } from "react";

interface Props {
  condition: string;
  language?: "es" | "en";
  height?: number;
}

const CONDITION_NARRATION_ES: Record<string, string> = {
  heart_failure:
    "El corazón está bombeando con menos fuerza. Estamos ayudándolo con medicamentos y monitoreando muy de cerca.",
  pneumonia:
    "Los pulmones tienen una infección. El tratamiento con antibióticos ya comenzó y los signos van mejorando.",
  stroke:
    "Hubo una interrupción del flujo en una parte del cerebro. El equipo está trabajando para restablecerlo.",
  renal_failure:
    "Los riñones están filtrando menos de lo habitual. Estamos ajustando los líquidos para apoyar su función.",
  myocardial_infarct:
    "Una zona del corazón tuvo un evento. Ya iniciamos el manejo y continuamos con monitoreo constante.",
};

/**
 * Lightweight placeholder for the production GLTF + Three.js viewer.
 * Apps embed this as a card; the patient-mobile app substitutes it with
 * a WebView pointing to the full Three.js scene.
 */
export function AnatomyViewer({ condition, language = "es", height = 280 }: Props) {
  const narration = CONDITION_NARRATION_ES[condition] || "Visualización anatómica no disponible aún.";
  const containerStyle: CSSProperties = {
    height,
    background: "linear-gradient(160deg, var(--color-primary), var(--color-primary-dark))",
    borderRadius: "var(--radius-md)",
    display: "flex",
    flexDirection: "column",
    justifyContent: "flex-end",
    color: "white",
    padding: "var(--space-4)",
    boxShadow: "var(--shadow-md)",
  };
  return (
    <div style={containerStyle}>
      <div
        style={{
          fontFamily: "var(--font-patient)",
          fontSize: 12,
          opacity: 0.8,
          textTransform: "uppercase",
          letterSpacing: 1,
        }}
      >
        Anatomía interactiva · {condition.replace(/_/g, " ")}
      </div>
      <div style={{ fontFamily: "var(--font-patient)", fontSize: 18, lineHeight: 1.4 }}>
        {language === "es" ? narration : "English narration TBD"}
      </div>
      <div style={{ fontSize: 12, opacity: 0.7, marginTop: "var(--space-2)" }}>
        (3D viewer loads in patient-mobile app via WebView)
      </div>
    </div>
  );
}
