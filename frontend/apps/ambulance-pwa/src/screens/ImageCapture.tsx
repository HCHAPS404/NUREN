export function ImageCapture() {
  return (
    <section style={{ display: "grid", gap: 12 }}>
      <h2 style={{ margin: 0 }}>Captura de imagen clínica</h2>
      <p style={{ color: "var(--color-text-secondary)" }}>
        Toma una imagen del trauma o herida. El motor de visión (MedGemma 4B o ONNX local) genera un
        <code> ClinicalVisionResult</code> validado.
      </p>
      <div
        style={{
          aspectRatio: "4 / 3",
          background: "var(--color-border)",
          borderRadius: "var(--radius-md)",
          display: "grid",
          placeItems: "center",
          color: "var(--color-text-muted)",
        }}
      >
        (preview cámara)
      </div>
      <button
        style={{
          padding: "14px 16px",
          background: "var(--color-action)",
          color: "white",
          borderRadius: "var(--radius-sm)",
          border: "none",
          fontWeight: 600,
        }}
      >
        Tomar foto
      </button>
    </section>
  );
}
