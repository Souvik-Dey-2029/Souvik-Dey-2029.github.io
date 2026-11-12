"use client";

import React, { createContext, useContext, useEffect, useState, useCallback, useRef } from "react";
import { useRouter, usePathname } from "next/navigation";
import { User, Session } from "@supabase/supabase-js";
import {
  getSupabase,
  clearAuthSession,
  setDevOfflineSession,
  getDevOfflineSession,
  isSupabaseConfigured,
} from "@/lib/supabase";

// Define the shape of authentication context state and actions
interface AuthContextType {
  user: User | null;
  session: Session | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  userEmail: string | null;
  isDemoMode: boolean;
  login: (email: string, sessionOrToken?: Session | string, redirectTo?: string) => void;
  logout: () => Promise<void>;
  refreshSession: () => Promise<Session | null>;
}

// Create React context for authentication with safe default values
const AuthContext = createContext<AuthContextType>({
  user: null,
  session: null,
  isAuthenticated: false,
  isLoading: true,
  userEmail: null,
  isDemoMode: true,
  login: () => {},
  logout: async () => {},
  refreshSession: async () => null,
});

/**
 * Custom hook to consume authentication context in any component.
 */
export const useAuth = () => useContext(AuthContext);

// Public routes that unauthenticated users can access freely
const PUBLIC_ROUTES = [
  "/",
  "/login",
  "/register",
  "/forgot-password",
  "/knowledge-base",
];

// Helper to determine whether a given pathname requires authentication
function isProtectedRoute(pathname: string): boolean {
  // If Public Demo Mode is active, bypass route protection so evaluators can freely explore
  if (process.env.NEXT_PUBLIC_DEMO_MODE !== "false") {
    return false;
  }
  if (PUBLIC_ROUTES.includes(pathname)) {
    return false;
  }
  return (
    pathname.startsWith("/dashboard") ||
    pathname.startsWith("/projects") ||
    pathname.startsWith("/analyses") ||
    pathname.startsWith("/findings") ||
    pathname.startsWith("/workspace") ||
    pathname.startsWith("/investigations") ||
    pathname.startsWith("/reports") ||
    pathname.startsWith("/settings")
  );
}

/**
 * Authentication provider component that manages Supabase sessions, token refreshing, and route protection.
 */
export function AuthProvider({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();

  const [session, setSession] = useState<Session | null>(null);
  const [user, setUser] = useState<User | null>(null);
  const [isAuthenticated, setIsAuthenticated] = useState<boolean>(false);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [userEmail, setUserEmail] = useState<string | null>(null);

  // Guard to prevent multiple simultaneous initialization evaluations
  const isInitializedRef = useRef(false);

  /**
   * Refreshes the active Supabase session and updates state.
   */
  const refreshSession = useCallback(async (): Promise<Session | null> => {
    const supabase = getSupabase();
    if (!supabase) return null;

    try {
      const { data, error } = await supabase.auth.refreshSession();
      if (error || !data.session) {
        console.warn("Session refresh returned no session or error:", error?.message);
        return null;
      }
      setSession(data.session);
      setUser(data.session.user);
      setUserEmail(data.session.user?.email || null);
      setIsAuthenticated(true);
      return data.session;
    } catch (err) {
      console.warn("Unexpected error during session refresh:", err);
      return null;
    }
  }, []);

  /**
   * Evaluates the initial authentication state on application load.
   */
  useEffect(() => {
    if (isInitializedRef.current) return;
    isInitializedRef.current = true;

    let isMounted = true;
    const supabase = getSupabase();

    async function initializeAuth() {
      try {
        if (supabase) {
          // 1. Fetch current session from Supabase local persistence
          const { data, error } = await supabase.auth.getSession();
          if (error) {
            console.warn("Supabase initial getSession error:", error.message);
          }

          let activeSession = data?.session || null;

          // 2. If session exists but is expired, attempt to refresh it
          if (activeSession) {
            const expiresAt = activeSession.expires_at ? activeSession.expires_at * 1000 : 0;
            if (expiresAt > 0 && Date.now() >= expiresAt - 30_000) {
              const refreshed = await refreshSession();
              if (refreshed) {
                activeSession = refreshed;
              }
            }
          }

          if (isMounted) {
            if (activeSession) {
              setSession(activeSession);
              setUser(activeSession.user);
              setUserEmail(activeSession.user?.email || null);
              setIsAuthenticated(true);
            } else if (process.env.NEXT_PUBLIC_DEMO_MODE !== "false") {
              // Public Demo Mode: grant instant evaluator session without credentials
              const demoUser = {
                id: "00000000-0000-0000-0000-000000000001",
                email: "evaluator@exploitreplay.demo",
                app_metadata: { provider: "demo" },
                user_metadata: { full_name: "Demo Evaluator", role: "demo" },
                aud: "authenticated",
                created_at: new Date().toISOString(),
              } as User;
              setSession(null);
              setUser(demoUser);
              setUserEmail(demoUser.email || null);
              setIsAuthenticated(true);
            } else {
              setSession(null);
              setUser(null);
              setUserEmail(null);
              setIsAuthenticated(false);
            }
          }
        } else {
          // Offline developer mode fallback when Supabase keys are not set
          const devSession = getDevOfflineSession();
          if (isMounted) {
            if (devSession) {
              setIsAuthenticated(true);
              setUserEmail(devSession.email);
            } else {
              setIsAuthenticated(false);
              setUserEmail(null);
            }
          }
        }
      } catch (err) {
        console.error("Authentication initialization failed:", err);
        if (isMounted) {
          setIsAuthenticated(false);
        }
      } finally {
        if (isMounted) {
          setIsLoading(false);
        }
      }
    }

    initializeAuth();

    // 3. Subscribe to Supabase authentication state changes
    let subscription: { unsubscribe: () => void } | null = null;
    if (supabase) {
      const { data: authListener } = supabase.auth.onAuthStateChange(
        async (event, newSession) => {
          if (!isMounted) return;

          if (event === "SIGNED_IN" || event === "TOKEN_REFRESHED" || event === "USER_UPDATED") {
            if (newSession) {
              setSession(newSession);
              setUser(newSession.user);
              setUserEmail(newSession.user?.email || null);
              setIsAuthenticated(true);
            }
          } else if (event === "SIGNED_OUT") {
            setSession(null);
            setUser(null);
            setUserEmail(null);
            setIsAuthenticated(false);
          }
          setIsLoading(false);
        }
      );
      subscription = authListener?.subscription || null;
    }

    return () => {
      isMounted = false;
      if (subscription) {
        subscription.unsubscribe();
      }
    };
  }, [refreshSession]);

  /**
   * Enforces client-side route protection and handles redirection once authentication state resolves.
   */
  useEffect(() => {
    // Never make routing decisions while initial authentication evaluation is in progress
    if (isLoading) return;

    const isDemoModeEnabled = process.env.NEXT_PUBLIC_DEMO_MODE !== "false";
    if (isDemoModeEnabled) {
      // In public demo mode, visiting /login or /register redirects directly to /dashboard
      if (pathname === "/login" || pathname === "/register") {
        router.replace("/dashboard");
      }
      return;
    }

    const requiresAuth = isProtectedRoute(pathname);

    if (!isAuthenticated && requiresAuth) {
      // Unauthenticated user trying to visit a protected route: preserve target destination
      const targetQuery = encodeURIComponent(
        typeof window !== "undefined"
          ? `${pathname}${window.location.search}`
          : pathname
      );
      router.replace(`/login?redirect=${targetQuery}`);
    } else if (isAuthenticated && (pathname === "/login" || pathname === "/register")) {
      // Authenticated user landing on login or register: redirect to preserved target or dashboard
      let destination = "/dashboard";
      if (typeof window !== "undefined") {
        const params = new URLSearchParams(window.location.search);
        const redirectParam = params.get("redirect");
        if (redirectParam && redirectParam.startsWith("/")) {
          destination = redirectParam;
        }
      }
      router.replace(destination);
    }
  }, [isAuthenticated, isLoading, pathname, router]);

  /**
   * Sets authentication state on login and redirects to the intended destination.
   */
  const login = useCallback(
    (email: string, sessionOrToken?: Session | string, redirectTo?: string) => {
      setUserEmail(email);
      setIsAuthenticated(true);

      if (sessionOrToken && typeof sessionOrToken === "object") {
        setSession(sessionOrToken);
        setUser(sessionOrToken.user);
      } else {
        const tokenString = typeof sessionOrToken === "string" ? sessionOrToken : "dev_authenticated_jwt_token";
        setDevOfflineSession(email, tokenString);
      }

      // Determine where to send the user after login
      let destination = redirectTo || "/dashboard";
      if (!redirectTo && typeof window !== "undefined") {
        const params = new URLSearchParams(window.location.search);
        const redirectParam = params.get("redirect");
        if (redirectParam && redirectParam.startsWith("/")) {
          destination = redirectParam;
        }
      }

      router.push(destination);
    },
    [router]
  );

  /**
   * Signs the user out, cleans up authentication state, and redirects to login.
   */
  const logout = useCallback(async () => {
    await clearAuthSession();
    setSession(null);
    setUser(null);
    setUserEmail(null);
    setIsAuthenticated(false);
    router.replace("/login");
  }, [router]);

  return (
    <AuthContext.Provider
      value={{
        user,
        session,
        isAuthenticated,
        isLoading,
        userEmail,
        isDemoMode: process.env.NEXT_PUBLIC_DEMO_MODE !== "false",
        login,
        logout,
        refreshSession,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}
