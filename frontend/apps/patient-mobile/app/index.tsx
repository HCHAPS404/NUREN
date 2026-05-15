import { Link } from "expo-router";
import { ScrollView, StyleSheet, Text, View } from "react-native";

const links = [
  { href: "/status", label: "Estado actual del paciente", emoji: "🩺" },
  { href: "/anatomy", label: "Anatomía interactiva", emoji: "🫀" },
  { href: "/documents", label: "Documentos clínicos", emoji: "📄" },
  { href: "/consent", label: "Firmar consentimiento", emoji: "✍️" },
] as const;

export default function HomeScreen() {
  return (
    <ScrollView contentContainerStyle={styles.container}>
      <Text style={styles.title}>Buenos días, Isabel</Text>
      <Text style={styles.subtitle}>
        Tu papá Carlos está en tratamiento activo. El equipo médico te mantendrá informada.
      </Text>
      <View style={styles.cards}>
        {links.map((link) => (
          <Link key={link.href} href={link.href} style={styles.card}>
            <Text style={styles.cardEmoji}>{link.emoji}</Text>
            <Text style={styles.cardLabel}>{link.label}</Text>
          </Link>
        ))}
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { padding: 20, gap: 20 },
  title: { fontSize: 28, fontWeight: "700", color: "#1A1A2E" },
  subtitle: { fontSize: 15, color: "#4A5568", lineHeight: 22 },
  cards: { gap: 12 },
  card: {
    padding: 18,
    backgroundColor: "white",
    borderRadius: 16,
    shadowColor: "#000",
    shadowOpacity: 0.08,
    shadowRadius: 8,
    elevation: 2,
  },
  cardEmoji: { fontSize: 28, marginBottom: 8 },
  cardLabel: { fontSize: 16, fontWeight: "600", color: "#1A1A2E" },
});
