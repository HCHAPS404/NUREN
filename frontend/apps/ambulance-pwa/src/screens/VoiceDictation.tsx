export function VoiceDictation() {
  return (
    <section style={{ display: "grid", gap: 12 }}>
      <h2 style={{ margin: 0 }}>Dictado por voz</h2>
      <p style={{ color: "var(--color-text-secondary)" }}>
        El audio se transcribe localmente con Whisper.cpp; el texto pasa al VoiceNoteAgent para
        estructurarlo como SOAP + FHIR.
      </p>
      <button
        style={{
          padding: "20px 16px",
          background: "var(--triage-red)",
          color: "white",
          borderRadius: 999,
          border: "none",
          fontWeight: 700,
          fontSize: 18,
        }}
      >
        ● Iniciar grabación
      </button>
      <textarea
        rows={6}
        readOnly
        placeholder="(transcripción aparecerá aquí)"
        style={{
          padding: "12px 14px",
          borderRadius: "var(--radius-sm)",
          border: "1px solid var(--color-border)",
        }}
      />
    </section>
  );
}
