import { Link } from "react-router-dom";

export function CaseActivation() {
  return (
    <section style={{ display: "grid", gap: 16 }}>
      <h1 style={{ margin: 0 }}>Activar caso</h1>
      <p style={{ color: "var(--color-text-secondary)" }}>
        Confirma la información básica del caso para iniciar la captura de biomarcadores y la
        evaluación pre-triage.
      </p>
      <label>
        Documento del paciente
        <input
          type="text"
          placeholder="cédula / documento"
          style={{
            width: "100%",
            marginTop: 8,
            padding: "12px 14px",
            borderRadius: "var(--radius-sm)",
            border: "1px solid var(--color-border)",
          }}
        />
      </label>
      <label>
        Motivo principal
        <textarea
          rows={3}
          placeholder="Dolor torácico, disnea, trauma…"
          style={{
            width: "100%",
            marginTop: 8,
            padding: "12px 14px",
            borderRadius: "var(--radius-sm)",
            border: "1px solid var(--color-border)",
          }}
        />
      </label>
      <Link
        to="/biomarkers"
        style={{
          padding: "14px 16px",
          background: "var(--color-action)",
          color: "white",
          textAlign: "center",
          borderRadius: "var(--radius-sm)",
          textDecoration: "none",
          fontWeight: 600,
        }}
      >
        Comenzar captura →
      </Link>
    </section>
  );
}
