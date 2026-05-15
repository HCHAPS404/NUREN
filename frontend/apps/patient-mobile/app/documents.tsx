import { Pressable, ScrollView, StyleSheet, Text } from "react-native";

export default function DocumentsScreen() {
  return (
    <ScrollView contentContainerStyle={styles.container}>
      <Text style={styles.title}>Documentos</Text>
      {["Resumen de alta", "Consentimiento informado", "Plan de cuidados"].map((label) => (
        <Pressable key={label} style={styles.card}>
          <Text style={styles.label}>{label}</Text>
          <Text style={styles.action}>Descargar PDF →</Text>
        </Pressable>
      ))}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { padding: 20, gap: 12 },
  title: { fontSize: 22, fontWeight: "700", color: "#1A1A2E", marginBottom: 8 },
  card: { padding: 16, backgroundColor: "white", borderRadius: 12 },
  label: { fontSize: 16, fontWeight: "600", color: "#1A1A2E" },
  action: { fontSize: 13, color: "#16C9B0", marginTop: 4 },
});
