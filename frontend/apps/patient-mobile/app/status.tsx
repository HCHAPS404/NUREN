import { ScrollView, StyleSheet, Text, View } from "react-native";

export default function StatusScreen() {
  return (
    <ScrollView contentContainerStyle={styles.container}>
      <Text style={styles.title}>Estado actual</Text>
      <View style={styles.card}>
        <Text style={styles.label}>Respiración</Text>
        <Text style={styles.value}>Mejorando</Text>
      </View>
      <View style={styles.card}>
        <Text style={styles.label}>Frecuencia cardíaca</Text>
        <Text style={styles.value}>Estable</Text>
      </View>
      <View style={styles.card}>
        <Text style={styles.label}>Próxima actualización</Text>
        <Text style={styles.value}>En 30 minutos</Text>
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { padding: 20, gap: 12 },
  title: { fontSize: 22, fontWeight: "700", color: "#1A1A2E", marginBottom: 8 },
  card: { padding: 16, backgroundColor: "white", borderRadius: 12 },
  label: { color: "#718096", fontSize: 13 },
  value: { fontSize: 20, fontWeight: "700", color: "#2A9D8F", marginTop: 4 },
});
