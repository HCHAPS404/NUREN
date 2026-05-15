export function BiomarkerCapture() {
  return (
    <section style={{ display: "grid", gap: 12 }}>
      <h2 style={{ margin: 0 }}>Biomarcadores (BLE)</h2>
      <p style={{ color: "var(--color-text-secondary)" }}>
        Conecta el oxímetro/monitor por Bluetooth o ingresa los valores manualmente.
      </p>
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 }}>
        {["SpO₂ (%)", "FC (lpm)", "FR (rpm)", "Temp (°C)", "PA sistólica", "PA diastólica"].map(
          (label) => (
            <label key={label} style={{ display: "grid", gap: 4 }}>
              <span style={{ fontSize: 12, color: "var(--color-text-muted)" }}>{label}</span>
              <input
                type="number"
                style={{
                  padding: "12px 14px",
                  borderRadius: "var(--radius-sm)",
                  border: "1px solid var(--color-border)",
                }}
              />
            </label>
          ),
        )}
      </div>
      <button
        style={{
          padding: "12px 16px",
          background: "var(--color-trust)",
          color: "white",
          borderRadius: "var(--radius-sm)",
          border: "none",
          fontWeight: 600,
        }}
      >
        Escanear dispositivos BLE
      </button>
    </section>
  );
}
