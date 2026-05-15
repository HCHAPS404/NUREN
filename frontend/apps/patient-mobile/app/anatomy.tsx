import { ScrollView, StyleSheet, Text } from "react-native";
import { WebView } from "react-native-webview";

const THREE_JS_HTML = `
<!DOCTYPE html>
<html>
<head>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
  body { margin:0; background: linear-gradient(160deg,#0F3460,#16C9B0); height:100vh;
         display:flex; align-items:center; justify-content:center; color:white;
         font-family: -apple-system, Roboto, sans-serif; text-align:center; padding:24px; }
  h1 { font-size: 24px; margin: 0 0 8px; }
  p  { font-size: 14px; opacity: 0.9; line-height: 1.5; }
  .pulse { width: 120px; height: 120px; border-radius: 60px;
           background: rgba(255,255,255,0.2); margin: 32px auto;
           animation: pulse 1.6s ease-in-out infinite; }
  @keyframes pulse { 0%,100%{ transform: scale(1); } 50%{ transform: scale(1.18); } }
</style>
</head>
<body>
  <div>
    <h1>Corazón · Insuficiencia cardíaca</h1>
    <div class="pulse"></div>
    <p>El corazón está bombeando con menos fuerza de lo habitual. Estamos ayudándolo con
       medicamentos que reducen la carga, y monitoreamos los signos vitales cada pocos minutos.</p>
    <p style="font-size:12px; opacity:0.7;">(Vista 3D Three.js completa en producción)</p>
  </div>
</body>
</html>
`;

export default function AnatomyScreen() {
  return (
    <ScrollView contentContainerStyle={styles.container}>
      <Text style={styles.title}>Anatomía interactiva</Text>
      <WebView
        originWhitelist={["*"]}
        source={{ html: THREE_JS_HTML }}
        style={{ height: 380, borderRadius: 16, overflow: "hidden" }}
      />
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { padding: 20, gap: 12 },
  title: { fontSize: 22, fontWeight: "700", color: "#1A1A2E" },
});
