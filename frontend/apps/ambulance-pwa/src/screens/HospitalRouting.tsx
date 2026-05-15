import { useEffect, useState } from "react";

interface HospitalOption {
  hospital_id: string;
  name: string;
  city?: string;
  eta_minutes?: number;
  distance_km?: number;
  specialties: string[];
  bed_count_available?: number;
  icu_count_available?: number;
}

export function HospitalRouting() {
  const [hospitals, setHospitals] = useState<HospitalOption[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const base = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";
    fetch(`${base}/api/v1/ambulance/routing?country_code=CO&lat=4.65&lng=-74.08`)
      .then((r) => r.json())
      .then((d) => setHospitals(d.hospitals ?? []))
      .catch(() => setHospitals([]))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <p>Cargando hospitales…</p>;

  return (
    <section style={{ display: "grid", gap: 12 }}>
      <h2 style={{ margin: 0 }}>Top 3 hospitales</h2>
      {hospitals.map((h) => (
        <div
          key={h.hospital_id}
          style={{
            padding: "var(--space-4)",
            background: "white",
            borderRadius: "var(--radius-md)",
            boxShadow: "var(--shadow-sm)",
          }}
        >
          <div style={{ fontWeight: 700 }}>{h.name}</div>
          <div style={{ fontSize: 13, color: "var(--color-text-muted)" }}>
            ETA {h.eta_minutes ?? "—"} min · {h.distance_km ?? "—"} km · {h.bed_count_available ?? 0} camas · {h.icu_count_available ?? 0} UCI
          </div>
          <div style={{ marginTop: 6, fontSize: 12 }}>
            Especialidades: {(h.specialties ?? []).join(", ")}
          </div>
        </div>
      ))}
    </section>
  );
}
