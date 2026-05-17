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
import { useAuth } from "@nuren/auth";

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
  const { isAuthenticated, role } = useAuth();

  return (
    <div className="dashboard">
      <header className="dashboard-header">
        <div className="header-left">
          <strong>NUREN · Doctor Dashboard</strong>
          {isAuthenticated && (
            <span className="header-role">{role}</span>
          )}
        </div>
        <div className="header-badges">
          <GamificationBadge id="streak" label="Streak 8d" earnedAt="2026-05-07" />
          <GamificationBadge
            id="dx_partner"
            label="Diagnostic Partner"
            earnedAt="2026-05-02"
            variant="highlight"
          />
        </div>
      </header>

      <div className="dashboard-grid">
        <aside className="panel panel-left">
          <h3 className="panel-title">Cola de triage</h3>
          {["PAT-001 · ROJO", "PAT-002 · NARANJA", "PAT-003 · AMARILLO", "PAT-004 · VERDE"].map((label) => (
            <div key={label} className="queue-item">
              {label}
            </div>
          ))}
        </aside>

        <section className="panel panel-center">
          <h2 className="panel-title">Historia clínica visual</h2>
          <PatientStory moments={STORY} mode="clinical" />
          <div className="section-block">
            <h3>Biomarcadores</h3>
            <BiomarkerChart
              metric="SpO₂"
              unit="%"
              data={SAMPLE_SPO2}
              warningRange={[92, 95]}
              criticalRange={[88, 92]}
            />
          </div>
          <div className="section-block">
            <h3>Anatomía interactiva</h3>
            <AnatomyViewer condition="heart_failure" language="es" />
          </div>
        </section>

        <aside className="panel panel-right">
          <h3 className="panel-title">Sugerencias AI</h3>
          <AIDecisionCard
            agent="DiagnosticAgent"
            grade="E2"
            suggestion="Sospecha de IC descompensada (73%). Considerar diuréticos + monitoreo cardiopulmonar."
            supporting_sources={["guia_clinica_iam_colombia.pdf", "sivigila_ira_2023.csv"]}
          />
          <div className="section-block">
            <h4 className="subsection-title">Factores SHAP</h4>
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

      <style>{`
        .dashboard {
          min-height: 100vh;
          display: grid;
          grid-template-rows: auto 1fr;
          background: var(--color-surface-alt);
        }
        .dashboard-header {
          padding: 14px 24px;
          background: var(--color-primary);
          color: white;
          display: flex;
          justify-content: space-between;
          align-items: center;
          box-shadow: var(--shadow-sm);
        }
        .header-left {
          display: flex;
          align-items: center;
          gap: 12px;
        }
        .header-role {
          font-size: 12px;
          opacity: 0.8;
          background: rgba(255,255,255,0.15);
          padding: 2px 10px;
          border-radius: 999px;
        }
        .header-badges {
          display: flex;
          gap: 12px;
        }
        .dashboard-grid {
          display: grid;
          grid-template-columns: 260px 1fr 300px;
          gap: 20px;
          padding: 24px;
          height: calc(100vh - 62px);
          overflow: hidden;
        }
        .panel {
          background: var(--color-surface);
          border-radius: var(--radius-md);
          padding: 20px;
          box-shadow: var(--shadow-sm);
          border: 1px solid var(--color-border);
          overflow-y: auto;
        }
        .panel-title {
          margin: 0 0 16px 0;
          font-size: 16px;
          font-weight: 600;
          color: var(--color-text-primary);
        }
        .subsection-title {
          margin: 0 0 8px 0;
          font-size: 14px;
          font-weight: 600;
        }
        .queue-item {
          padding: 10px 12px;
          margin-bottom: 6px;
          background: var(--color-surface-alt);
          border-radius: var(--radius-sm);
          border: 1px solid var(--color-border-light);
          font-size: 13px;
        }
        .queue-item:hover {
          background: var(--color-surface-hover);
          border-color: var(--color-primary-light);
        }
        .section-block {
          margin-top: 24px;
        }
        @media (max-width: 1024px) {
          .dashboard-grid {
            grid-template-columns: 1fr;
            height: auto;
          }
        }
      `}</style>
    </div>
  );
}
