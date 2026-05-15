import { AIDecisionCard } from "@nuren/ui-components";

export function TriageResult() {
  return (
    <section style={{ display: "grid", gap: 16 }}>
      <h2 style={{ margin: 0 }}>Resultado AI Triage</h2>
      <div
        style={{
          padding: "var(--space-4)",
          background: "white",
          borderRadius: "var(--radius-md)",
          boxShadow: "var(--shadow-sm)",
        }}
      >
        <div style={{ fontSize: 12, color: "var(--color-text-muted)" }}>Urgency score</div>
        <div style={{ fontSize: 56, fontWeight: 800, color: "var(--triage-orange)" }}>72</div>
        <div style={{ fontSize: 14 }}>MTS: <strong>NARANJA</strong> · Confidence: MEDIUM</div>
      </div>
      <AIDecisionCard
        agent="TriageAgent"
        grade="E2"
        suggestion="Sospecha de IC descompensada (probabilidad 73%). Trauma pulmonar excluido por análisis de imagen."
        supporting_sources={["sivigila_ira_2023.csv", "guia_clinica_iam_colombia.pdf"]}
      />
    </section>
  );
}
