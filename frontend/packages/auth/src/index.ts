import { useCallback, useEffect, useMemo, useState } from "react";

const STORAGE_KEY = "nuren.auth.session";

export interface AuthSession {
  access_token: string;
  refresh_token: string;
  user_token: string;
  role: string;
  expires_at?: string;
}

/* ── Storage helpers ───────────────────────────────────────────── */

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

/* ── JWT helpers ───────────────────────────────────────────────── */

function decodeJwt(token: string): { exp?: number } | null {
  try {
    const payload = token.split(".")[1];
    return JSON.parse(atob(payload));
  } catch {
    return null;
  }
}

function isExpired(token: string): boolean {
  const decoded = decodeJwt(token);
  if (!decoded?.exp) return false;
  return Date.now() >= decoded.exp * 1000;
}

function expiresIn(token: string): number {
  const decoded = decodeJwt(token);
  if (!decoded?.exp) return Infinity;
  return decoded.exp * 1000 - Date.now();
}

/* ── Auth hook ─────────────────────────────────────────────────── */

export function useAuth() {
  const [session, setSession] = useState<AuthSession | null>(() => loadSession());
  const [loading, setLoading] = useState(false);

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

  const updateTokens = useCallback(
    (tokens: { access_token: string; refresh_token: string }) => {
      if (!session) return;
      const updated: AuthSession = {
        ...session,
        access_token: tokens.access_token,
        refresh_token: tokens.refresh_token,
      };
      saveSession(updated);
      setSession(updated);
    },
    [session],
  );

  const isValid = useMemo(() => {
    if (!session?.access_token) return false;
    return !isExpired(session.access_token);
  }, [session?.access_token]);

  return {
    session,
    isAuthenticated: session !== null && isValid,
    isValid,
    loading,
    role: session?.role ?? null,
    accessToken: session?.access_token ?? null,
    refreshToken: session?.refresh_token ?? null,
    userToken: session?.user_token ?? null,
    tokenExpiresIn: session?.access_token ? expiresIn(session.access_token) : 0,
    login,
    logout,
    updateTokens,
    setLoading,
  };
}

export type { AuthSession as AuthState };
