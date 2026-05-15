import { Pressable, ScrollView, StyleSheet, Text } from "react-native";

export default function ConsentScreen() {
  return (
    <ScrollView contentContainerStyle={styles.container}>
      <Text style={styles.title}>Firmar consentimiento</Text>
      <Text style={styles.body}>
        Se solicita su autorización para realizar un ecocardiograma. Este procedimiento es seguro y
        permite evaluar el funcionamiento del corazón de su familiar.
      </Text>
      <Pressable style={styles.primary}>
        <Text style={styles.primaryLabel}>Autorizar con Face ID</Text>
      </Pressable>
      <Pressable style={styles.secondary}>
        <Text style={styles.secondaryLabel}>No autorizar por ahora</Text>
      </Pressable>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { padding: 20, gap: 16 },
  title: { fontSize: 22, fontWeight: "700", color: "#1A1A2E" },
  body: { fontSize: 15, color: "#4A5568", lineHeight: 22 },
  primary: { padding: 18, backgroundColor: "#16C9B0", borderRadius: 12, alignItems: "center" },
  primaryLabel: { color: "white", fontWeight: "700", fontSize: 16 },
  secondary: { padding: 18, borderRadius: 12, borderWidth: 1, borderColor: "#E2E8F0", alignItems: "center" },
  secondaryLabel: { color: "#1A1A2E", fontWeight: "600", fontSize: 15 },
});
