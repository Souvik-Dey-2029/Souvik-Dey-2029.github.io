import { createClient, SupabaseClient, Session } from "@supabase/supabase-js";

const supabaseUrl = process.env.NEXT_PUBLIC_SUPABASE_URL || "";
const supabaseAnonKey = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY || "";

export const isSupabaseConfigured = Boolean(
  supabaseUrl &&
  supabaseAnonKey &&
  !supabaseUrl.includes("your-project-id")
);

// 14 days in milliseconds
export const INACTIVITY_TIMEOUT_MS = 14 * 24 * 60 * 60 * 1000;
const LAST_ACTIVITY_KEY = "er_auth_last_activity_ts";
const PERSISTENT_SESSION_KEY = "er_authenticated_session";

// Singleton instance of Supabase Client
let supabaseInstance: SupabaseClient | null = null;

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
      },
    });
  }
  return supabaseInstance;
}

/**
 * Updates the user inactivity timestamp.
 * Throttled to execute at most once per 60 seconds to avoid excessive storage writes.
 */
let lastThrottleTime = 0;
export function recordUserActivity(): void {
  if (typeof window === "undefined") return;
  const now = Date.now();
  if (now - lastThrottleTime > 60_000) {
    lastThrottleTime = now;
    try {
      localStorage.setItem(LAST_ACTIVITY_KEY, now.toString());
    } catch {
      // Ignore quota errors
    }
  }
}

/**
 * Checks whether user session has expired due to 14 days of inactivity.
 */
export function isSessionExpiredDueToInactivity(): boolean {
  if (typeof window === "undefined") return false;
  try {
    const lastActivityStr = localStorage.getItem(LAST_ACTIVITY_KEY);
    if (!lastActivityStr) return false;
    const lastActivity = parseInt(lastActivityStr, 10);
    if (isNaN(lastActivity)) return false;
    return Date.now() - lastActivity > INACTIVITY_TIMEOUT_MS;
  } catch {
    return false;
  }
}

/**
 * Clears the active session and inactivity tracking.
 */
export async function clearAuthSession(): Promise<void> {
  if (typeof window !== "undefined") {
    try {
      localStorage.removeItem(LAST_ACTIVITY_KEY);
      localStorage.removeItem(PERSISTENT_SESSION_KEY);
      localStorage.removeItem("exploitreplay_demo_token");
      // Clear cookie
      document.cookie = "er_authenticated=; path=/; max-age=0; SameSite=Lax";
    } catch {
      // Ignore
    }
  }

  const supabase = getSupabase();
  if (supabase) {
    try {
      await supabase.auth.signOut();
    } catch {
      // Ignore
    }
  }
}

/**
 * Sets local session status after successful sign in or registration.
 */
export function setLocalSessionActive(token?: string, userEmail?: string): void {
  if (typeof window === "undefined") return;
  const now = Date.now();
  localStorage.setItem(LAST_ACTIVITY_KEY, now.toString());
  localStorage.setItem(PERSISTENT_SESSION_KEY, JSON.stringify({
    authenticated: true,
    email: userEmail || "auditor@exploitreplay.io",
    token: token || "er_live_session_token",
    loginTime: now,
  }));
  // Set lightweight http-friendly cookie so middleware or client checks can read session state
  document.cookie = `er_authenticated=true; path=/; max-age=${14 * 24 * 3600}; SameSite=Lax`;
}

/**
 * Checks if there is a currently valid, non-expired session.
 */
export async function checkSessionValid(): Promise<boolean> {
  if (typeof window === "undefined") return false;

  // 1. Check inactivity timeout
  if (isSessionExpiredDueToInactivity()) {
    await clearAuthSession();
    return false;
  }

  // 2. Check Supabase session if configured
  const supabase = getSupabase();
  if (supabase) {
    try {
      const { data } = await supabase.auth.getSession();
      if (data?.session) {
        recordUserActivity();
        return true;
      }
    } catch {
      // Continue to local check
    }
  }

  // 3. Check persistent session
  const sessionStr = localStorage.getItem(PERSISTENT_SESSION_KEY);
  if (sessionStr) {
    try {
      const session = JSON.parse(sessionStr);
      if (session?.authenticated) {
        recordUserActivity();
        return true;
      }
    } catch {
      // Continue
    }
  }

  return false;
}

/**
 * Returns the current JWT access token or null if unauthenticated.
 */
export async function getAuthToken(): Promise<string | null> {
  if (typeof window === "undefined") return null;

  // Inactivity check
  if (isSessionExpiredDueToInactivity()) {
    await clearAuthSession();
    return null;
  }

  recordUserActivity();

  const supabase = getSupabase();
  if (supabase) {
    try {
      const { data } = await supabase.auth.getSession();
      if (data?.session?.access_token) {
        return data.session.access_token;
      }
    } catch {
      // Fallback
    }
  }

  const sessionStr = localStorage.getItem(PERSISTENT_SESSION_KEY);
  if (sessionStr) {
    try {
      const parsed = JSON.parse(sessionStr);
      if (parsed?.token) return parsed.token;
    } catch {
      // Ignore
    }
  }

  return localStorage.getItem("exploitreplay_demo_token") || null;
}
