import { NavLink, Route, Routes } from "react-router-dom";
import { useAuthContext } from "@nuren/auth/AuthProvider";

import { ConnectivityBanner } from "./components/ConnectivityBanner";
import { BiomarkerCapture } from "./screens/BiomarkerCapture";
import { CaseActivation } from "./screens/CaseActivation";
import { HospitalRouting } from "./screens/HospitalRouting";
import { ImageCapture } from "./screens/ImageCapture";
import { PreAlertConfirm } from "./screens/PreAlertConfirm";
import { TriageResult } from "./screens/TriageResult";
import { VoiceDictation } from "./screens/VoiceDictation";

export function App() {
  const { isAuthenticated, role } = useAuthContext();

  return (
    <div className="app-shell">
      <header className="app-header">
        <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
          <strong>NUREN · Ambulancia</strong>
          {isAuthenticated && (
            <span style={{ fontSize: 12, opacity: 0.8, background: "rgba(255,255,255,0.15)", padding: "2px 10px", borderRadius: 999 }}>
              {role}
            </span>
          )}
        </div>
        <span style={{ fontSize: 12, opacity: 0.8 }}>AMB-007</span>
      </header>
      <ConnectivityBanner />
      <main className="app-main">
        <Routes>
          <Route path="/" element={<CaseActivation />} />
          <Route path="/biomarkers" element={<BiomarkerCapture />} />
          <Route path="/image" element={<ImageCapture />} />
          <Route path="/voice" element={<VoiceDictation />} />
          <Route path="/triage" element={<TriageResult />} />
          <Route path="/routing" element={<HospitalRouting />} />
          <Route path="/prealert" element={<PreAlertConfirm />} />
        </Routes>
      </main>
      <nav className="app-nav">
        <NavLink to="/">Activar</NavLink>
        <NavLink to="/biomarkers">Vitales</NavLink>
        <NavLink to="/image">Imagen</NavLink>
        <NavLink to="/voice">Voz</NavLink>
        <NavLink to="/triage">Triage</NavLink>
        <NavLink to="/routing">Ruta</NavLink>
      </nav>
    </div>
  );
}
