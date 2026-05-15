import { useCallback, useEffect, useState } from "react";

const STORAGE_KEY = "nuren.auth.session";

export interface AuthSession {
  access_token: string;
  refresh_token: string;
  user_token: string;
  role: string;
  expires_at?: string;
}

export function loadSession(): AuthSession | null {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    return raw ? (JSON.parse(raw) as AuthSession) : null;
  } catch {
    return null;
  }
}

export function saveSession(session: AuthSession): void {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(session));
}

export function clearSession(): void {
  localStorage.removeItem(STORAGE_KEY);
}

export function useAuth() {
  const [session, setSession] = useState<AuthSession | null>(() => loadSession());

  useEffect(() => {
    const onStorage = (e: StorageEvent) => {
      if (e.key === STORAGE_KEY) {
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

  return {
    session,
    isAuthenticated: session !== null,
    role: session?.role ?? null,
    accessToken: session?.access_token ?? null,
    login,
    logout,
  };
}
