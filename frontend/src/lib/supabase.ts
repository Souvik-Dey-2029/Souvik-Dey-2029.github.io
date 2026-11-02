import { createClient, SupabaseClient } from "@supabase/supabase-js";

const supabaseUrl = process.env.NEXT_PUBLIC_SUPABASE_URL || "";
const supabaseAnonKey = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY || "";

export const isSupabaseConfigured = Boolean(
  supabaseUrl &&
  supabaseAnonKey &&
  !supabaseUrl.includes("your-project-id")
);

// Singleton instance of Supabase Client
let supabaseInstance: SupabaseClient | null = null;

export function getSupabase(): SupabaseClient | null {
  if (!isSupabaseConfigured) {
    return null;
  }
  if (!supabaseInstance) {
    supabaseInstance = createClient(supabaseUrl, supabaseAnonKey);
  }
  return supabaseInstance;
}

/**
 * Returns the current JWT access token or empty string if unauthenticated.
 */
export async function getAuthToken(): Promise<string | null> {
  // If stored in localStorage (e.g. demo mode or Supabase session)
  if (typeof window !== "undefined") {
    const demoToken = localStorage.getItem("exploitreplay_demo_token");
    if (demoToken) return demoToken;
  }

  const supabase = getSupabase();
  if (!supabase) return null;

  const { data } = await supabase.auth.getSession();
  return data.session?.access_token || null;
}

