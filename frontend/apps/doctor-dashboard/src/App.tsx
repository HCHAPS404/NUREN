import {
  AIDecisionCard,
  AnatomyViewer,
  BiomarkerChart,
  GamificationBadge,
  PatientStory,
  SHAPPlot,
  type BiomarkerPoint,
  type StoryMoment,
} from "@nuren/ui-components";

const NOW = Date.now();
const SAMPLE_SPO2: BiomarkerPoint[] = Array.from({ length: 30 }, (_, i) => ({
  timestamp: new Date(NOW - (30 - i) * 60_000).toISOString(),
  value: 96 - Math.sin(i / 3) * 2 - (i > 20 ? (i - 20) * 0.4 : 0),
}));

const STORY: StoryMoment[] = [
  {
    timestamp: new Date(NOW - 90 * 60_000).toISOString(),
    severity_level: "moderate",
    description_clinical: "Llegada a urgencias. SpO₂ 93%, FC 104, FR 22. CPOT 4/8.",
    description_family: "Tu papá llegó al hospital. Está respirando con algo de dificultad.",
    biomarkers: { spo2: 93, hr: 104, rr: 22 },
    source: "vision_analysis_log + biomarker_readings",
  },
  {
    timestamp: new Date(NOW - 60 * 60_000).toISOString(),
    severity_level: "high",
    description_clinical: "DiagnosticAgent (E2): IC descompensada 73%, EPOC exacerbado 58%.",
    description_family: "El equipo médico ya tiene una idea clara y comenzó tratamiento.",
    action: "Orden: troponina + BNP + ECG 12 derivaciones",
    source: "ai_decision_log#diag-001",
  },
  {
    timestamp: new Date(NOW - 15 * 60_000).toISOString(),
    severity_level: "moderate",
    description_clinical: "Troponina positiva. Ingreso a UCI cardiológica.",
    description_family: "Las pruebas confirmaron lo que sospechaba el equipo. Será trasladado a una unidad especial.",
  },
];

export function App() {
  return (
    <div className="dashboard">
      <header className="dashboard-header">
        <strong>NUREN · Doctor Dashboard</strong>
        <div style={{ display: "flex", gap: 12 }}>
          <GamificationBadge id="streak" label="Streak 8d" earnedAt="2026-05-07" />
          <GamificationBadge
            id="dx_partner"
            label="Diagnostic Partner"
            earnedAt="2026-05-02"
            variant="highlight"
          />
        </div>
      </header>

      <aside className="dashboard-panel left">
        <h3 style={{ marginTop: 0 }}>Cola de triage</h3>
        {["PAT-001 · ROJO", "PAT-002 · NARANJA", "PAT-003 · AMARILLO", "PAT-004 · VERDE"].map((label) => (
          <div
            key={label}
            style={{
              padding: 10,
              marginBottom: 6,
              background: "white",
              borderRadius: 8,
              border: "1px solid var(--color-border)",
            }}
          >
            {label}
          </div>
        ))}
      </aside>

      <section className="dashboard-panel central">
        <h2 style={{ marginTop: 0 }}>Historia clínica visual</h2>
        <PatientStory moments={STORY} mode="clinical" />
        <div style={{ marginTop: 24 }}>
          <h3>Biomarcadores</h3>
          <BiomarkerChart
            metric="SpO₂"
            unit="%"
            data={SAMPLE_SPO2}
            warningRange={[92, 95]}
            criticalRange={[88, 92]}
          />
        </div>
        <div style={{ marginTop: 24 }}>
          <h3>Anatomía interactiva</h3>
          <AnatomyViewer condition="heart_failure" language="es" />
        </div>
      </section>

      <aside className="dashboard-panel right">
        <h3 style={{ marginTop: 0 }}>Sugerencias AI</h3>
        <AIDecisionCard
          agent="DiagnosticAgent"
          grade="E2"
          suggestion="Sospecha de IC descompensada (73%). Considerar diuréticos + monitoreo cardiopulmonar."
          supporting_sources={["guia_clinica_iam_colombia.pdf", "sivigila_ira_2023.csv"]}
        />
        <div style={{ marginTop: 16 }}>
          <h4 style={{ marginBottom: 8 }}>Factores SHAP</h4>
          <SHAPPlot
            items={[
              { feature: "spo2_trend_slope_4h", shap_value: -0.18, feature_value: -0.45 },
              { feature: "rr_mean_1h", shap_value: 0.12, feature_value: 22 },
              { feature: "news2_score_current", shap_value: 0.09, feature_value: 6 },
              { feature: "hr_hrv_rmssd", shap_value: -0.05, feature_value: 12 },
            ]}
          />
        </div>
      </aside>
    </div>
  );
}
