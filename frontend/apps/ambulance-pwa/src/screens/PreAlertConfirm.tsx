export function PreAlertConfirm() {
  return (
    <section style={{ display: "grid", gap: 12 }}>
      <h2 style={{ margin: 0 }}>Confirmar pre-alerta FHIR</h2>
      <p style={{ color: "var(--color-text-secondary)" }}>
        Se enviará un FHIR Bundle (Encounter + Observation + extensiones AI) al hospital
        seleccionado.
      </p>
      <button
        style={{
          padding: "16px",
          background: "var(--color-action)",
          color: "white",
          fontWeight: 700,
          border: "none",
          borderRadius: "var(--radius-sm)",
        }}
      >
        Enviar pre-alerta
      </button>
    </section>
  );
}
