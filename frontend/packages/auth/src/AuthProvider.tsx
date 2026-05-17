import { createContext, useContext, useState, useCallback, useEffect, type ReactNode } from "react";
import { ApiProvider, type ApiConfig } from "@nuren/api-client";
import { loadSession, clearSession, saveSession, type AuthSession } from "./index";

interface AuthContextValue {
  session: AuthSession | null;
  isAuthenticated: boolean;
  role: string | null;
  accessToken: string | null;
  userToken: string | null;
  login: (session: AuthSession) => void;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function useAuthContext(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuthContext must be used within <AuthProvider>");
  return ctx;
}

interface AuthProviderProps {
  apiConfig?: Partial<ApiConfig>;
  children: ReactNode;
}

export function AuthProvider({ apiConfig, children }: AuthProviderProps) {
  const [session, setSession] = useState<AuthSession | null>(() => loadSession());

  useEffect(() => {
    const onStorage = (e: StorageEvent) => {
      if (e.key === "nuren.auth.session") {
        setSession(e.newValue ? (JSON.parse(e.newValue) as AuthSession) : null);
      }
    };
    window.addEventListener("storage", onStorage);
    return () => window.removeEventListener("storage", onStorage);
  }, []);

  const login = useCallback((next: AuthSession) => {
    saveSession(next);
    setSession(next);
  }, []);

  const logout = useCallback(() => {
    clearSession();
    setSession(null);
  }, []);

  const getAccessToken = useCallback(() => session?.access_token ?? null, [session?.access_token]);
  const getRefreshToken = useCallback(() => session?.refresh_token ?? null, [session?.refresh_token]);

  const onTokenRefreshed = useCallback(
    (tokens: { access_token: string; refresh_token: string }) => {
      if (!session) return;
      const updated = { ...session, ...tokens };
      saveSession(updated);
      setSession(updated);
    },
    [session],
  );

  const onUnauthorized = useCallback(() => {
    clearSession();
    setSession(null);
  }, []);

  const value: AuthContextValue = {
    session,
    isAuthenticated: session !== null,
    role: session?.role ?? null,
    accessToken: session?.access_token ?? null,
    userToken: session?.user_token ?? null,
    login,
    logout,
  };

  return (
    <AuthContext.Provider value={value}>
      <ApiProvider
        config={{
          ...apiConfig,
          getAccessToken,
          getRefreshToken,
          onTokenRefreshed,
          onUnauthorized,
        }}
      >
        {children}
      </ApiProvider>
    </AuthContext.Provider>
  );
}
