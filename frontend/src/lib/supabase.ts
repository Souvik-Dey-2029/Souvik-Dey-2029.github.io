import { createClient, SupabaseClient, Session, User } from "@supabase/supabase-js";

// Read Supabase environment variables from Next.js public env
const supabaseUrl = process.env.NEXT_PUBLIC_SUPABASE_URL || "";
const supabaseAnonKey = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY || "";

// Verify if genuine Supabase credentials are configured
export const isSupabaseConfigured = Boolean(
  supabaseUrl &&
  supabaseAnonKey &&
  !supabaseUrl.includes("your-project-ref") &&
  !supabaseUrl.includes("your-project-id")
);

// Singleton Supabase Client instance
let supabaseInstance: SupabaseClient | null = null;

// Key used strictly for offline local development fallback
const DEV_SESSION_KEY = "er_dev_offline_session";

/**
 * Returns the singleton Supabase client configured for persistent browser sessions.
 */
export function getSupabase(): SupabaseClient | null {
  if (!isSupabaseConfigured) {
    return null;
  }
  if (!supabaseInstance) {
    supabaseInstance = createClient(supabaseUrl, supabaseAnonKey, {
      auth: {
        persistSession: true,
        autoRefreshToken: true,
        detectSessionInUrl: true,
        storage: typeof window !== "undefined" ? window.localStorage : undefined,
      },
    });
  }
  return supabaseInstance;
}

/**
 * Retrieves the current valid JWT access token, automatically refreshing expired sessions via Supabase.
 */
export async function getValidAccessToken(): Promise<string | null> {
  if (typeof window === "undefined") return null;

  const supabase = getSupabase();
  if (supabase) {
    try {
      // 1. Check existing session from Supabase storage
      const { data: sessionData, error: sessionError } = await supabase.auth.getSession();
      if (sessionError) {
        console.warn("Error reading Supabase session:", sessionError.message);
        return null;
      }

      const session = sessionData?.session;
      if (!session) return null;

      // 2. If token is expired or within 60 seconds of expiration, refresh it immediately
      const expiresAt = session.expires_at ? session.expires_at * 1000 : 0;
      const isExpiringSoon = expiresAt > 0 && Date.now() >= expiresAt - 60_000;

      if (isExpiringSoon) {
        const { data: refreshData, error: refreshError } = await supabase.auth.refreshSession();
        if (refreshError) {
          console.warn("Failed to refresh Supabase session:", refreshError.message);
          return null;
        }
        return refreshData?.session?.access_token || null;
      }

      return session.access_token;
    } catch (err) {
      console.warn("Unexpected error getting access token:", err);
      return null;
    }
  }

  // Fallback for offline local development when Supabase credentials are not configured
  try {
    const devSession = localStorage.getItem(DEV_SESSION_KEY);
    if (devSession) {
      const parsed = JSON.parse(devSession);
      return parsed?.token || null;
    }
  } catch {
    // Ignore JSON parse errors
  }

  return null;
}


/**
 * Clears the active session and signs out from Supabase Auth.
 */
export async function clearAuthSession(): Promise<void> {
  const supabase = getSupabase();
  if (supabase) {
    try {
      await supabase.auth.signOut();
    } catch (err) {
      console.warn("Supabase sign out error:", err);
    }
  }

  if (typeof window !== "undefined") {
    try {
      localStorage.removeItem(DEV_SESSION_KEY);
      localStorage.removeItem("er_user_email");
      // Clear legacy cookie if present
      document.cookie = "er_authenticated=; path=/; max-age=0; SameSite=Lax";
    } catch {
      // Ignore storage access errors
    }
  }
}

/**
 * Saves a local offline session when running without external Supabase credentials.
 */
export function setDevOfflineSession(email: string, token: string = "dev_authenticated_jwt_token"): void {
  if (typeof window === "undefined") return;
  try {
    localStorage.setItem(
      DEV_SESSION_KEY,
      JSON.stringify({
        authenticated: true,
        email,
        token,
        savedAt: Date.now(),
      })
    );
    localStorage.setItem("er_user_email", email);
  } catch {
    // Ignore storage quota errors
  }
}

/**
 * Checks whether an offline developer session exists.
 */
export function getDevOfflineSession(): { email: string; token: string } | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = localStorage.getItem(DEV_SESSION_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw);
    if (parsed?.authenticated && parsed?.token) {
      return { email: parsed.email, token: parsed.token };
    }
  } catch {
    // Ignore parse error
  }
  return null;
}

// Backward-compatible alias for existing callers
export const getAuthToken = getValidAccessToken;

