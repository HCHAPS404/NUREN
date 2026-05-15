import { Stack } from "expo-router";

export default function RootLayout() {
  return (
    <Stack
      screenOptions={{
        headerStyle: { backgroundColor: "#0F3460" },
        headerTintColor: "white",
        headerTitleStyle: { fontWeight: "700" },
      }}
    >
      <Stack.Screen name="index" options={{ title: "NUREN" }} />
      <Stack.Screen name="anatomy" options={{ title: "Anatomía" }} />
      <Stack.Screen name="status" options={{ title: "Estado" }} />
      <Stack.Screen name="documents" options={{ title: "Documentos" }} />
      <Stack.Screen name="consent" options={{ title: "Firmar consentimiento" }} />
    </Stack>
  );
}
