"use client";

import React, { createContext, useContext, useEffect, useState } from "react";
import { useRouter, usePathname } from "next/navigation";
import {
  checkSessionValid,
  clearAuthSession,
  setLocalSessionActive,
  recordUserActivity,
  getSupabase,
} from "@/lib/supabase";

interface AuthContextType {
  isAuthenticated: boolean;
  isLoading: boolean;
  userEmail: string | null;
  login: (email: string, token?: string) => void;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType>({
  isAuthenticated: false,
  isLoading: true,
  userEmail: null,
  login: () => {},
  logout: async () => {},
});

export const useAuth = () => useContext(AuthContext);

// Routes accessible publicly without logging in
const PUBLIC_ROUTES = ["/", "/login", "/register", "/forgot-password"];

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();
  const [isAuthenticated, setIsAuthenticated] = useState<boolean>(false);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [userEmail, setUserEmail] = useState<string | null>(null);

  // Check initial authentication status
  useEffect(() => {
    let isMounted = true;

    async function evaluateAuth() {
      try {
        const isValid = await checkSessionValid();
        if (isMounted) {
          setIsAuthenticated(isValid);
          if (isValid) {
            const savedEmail = localStorage.getItem("er_user_email") || "auditor@exploitreplay.io";
            setUserEmail(savedEmail);
          }
        }
      } catch (err) {
        if (isMounted) setIsAuthenticated(false);
      } finally {
        if (isMounted) setIsLoading(false);
      }
    }

    evaluateAuth();

    // Listen to Supabase auth state change if configured
    const supabase = getSupabase();
    let authListener: any = null;
    if (supabase) {
      const { data } = supabase.auth.onAuthStateChange(async (event, session) => {
        if (session) {
          setIsAuthenticated(true);
          setUserEmail(session.user?.email || null);
          recordUserActivity();
        } else if (event === "SIGNED_OUT") {
          setIsAuthenticated(false);
          setUserEmail(null);
        }
      });
      authListener = data?.subscription;
    }

    // Attach user activity listeners to update the 14-day inactivity clock
    const handleActivity = () => recordUserActivity();
    window.addEventListener("pointerdown", handleActivity, { passive: true });
    window.addEventListener("keydown", handleActivity, { passive: true });

    return () => {
      isMounted = false;
      if (authListener) authListener.unsubscribe();
      window.removeEventListener("pointerdown", handleActivity);
      window.removeEventListener("keydown", handleActivity);
    };
  }, []);

  // Route protection & redirection handling:
  // 1. Unauthenticated users accessing protected routes -> redirect to /login
  // 2. Authenticated users visiting /login -> redirect to / (the landing page)
  useEffect(() => {
    if (isLoading) return;

    const isPublic = PUBLIC_ROUTES.includes(pathname);

    if (!isAuthenticated && !isPublic) {
      // Unauthenticated access to protected route -> Redirect to login
      router.replace("/login");
    } else if (isAuthenticated && pathname === "/login") {
      // Authenticated user on login page -> Redirect to original landing page (/)
      router.replace("/");
    }
  }, [isAuthenticated, isLoading, pathname, router]);

  const login = (email: string, token?: string) => {
    setLocalSessionActive(token, email);
    setIsAuthenticated(true);
    setUserEmail(email);
    localStorage.setItem("er_user_email", email);
    // After login, redirect to the original landing page (/) as requested
    router.push("/");
  };

  const logout = async () => {
    await clearAuthSession();
    setIsAuthenticated(false);
    setUserEmail(null);
    localStorage.removeItem("er_user_email");
    // After logout, landing page remains publicly accessible
    router.replace("/");
  };

  return (
    <AuthContext.Provider
      value={{
        isAuthenticated,
        isLoading,
        userEmail,
        login,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}
