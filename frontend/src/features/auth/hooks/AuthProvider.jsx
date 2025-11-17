"use client";

import React, { createContext, useContext, useEffect, useMemo, useState } from "react";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import * as authApi from "@/features/auth/api/auth.api";
import {
  getDataFromLocalStorage,
  storeInLocalStorage,
  removeFromLocalStorage,
} from "@/utils/utils";
import { install401Redirect } from "@/app/lib/http"; // <- axios 401 interceptor

const AuthContext = createContext(null);

const AUTH_PAGES = ["/login", "/forgot-password", "/reset-password"];

export default function AuthProvider({ children }) {
  const router = useRouter();
  const pathname = usePathname();
  const searchParams = useSearchParams();
  const [isAuthenticated, setIsAuthenticated] = useState("loading"); // "loading" | "auth" | "unauth"
  const [user, setUser] = useState(null);

  // Install a single 401 -> logout redirect handler
  useEffect(() => {
    install401Redirect(() => {
      removeFromLocalStorage("authUser");
      setUser(null);
      setIsAuthenticated("unauth");
      router.replace("/login");
    });
  }, [router]);

  // Hydrate from localStorage on mount
  useEffect(() => {
    const existing = getDataFromLocalStorage("authUser");
    if (existing?.token && existing?.userId) {
      setUser(existing);
      setIsAuthenticated("auth");
    } else {
      setIsAuthenticated("unauth");
    }
  }, []);

  // Simple route guard: if unauth and on a protected page -> go to /login?next=<path>
  useEffect(() => {
    if (isAuthenticated === "unauth") {
      const p = pathname ?? "";
      const isAuthPage = AUTH_PAGES.some((ap) => p === ap || p.startsWith(ap + "/"));
      if (!isAuthPage) {
        const next = encodeURIComponent(p + (typeof window !== "undefined" ? window.location.search : ""));
        router.replace(`/login?next=${next}`);
      }
    }
  }, [isAuthenticated, pathname, router]);

  const authenticateUser = (userId, token) => {
    const authUser = { userId, token };
    setUser(authUser);
    storeInLocalStorage("authUser", authUser);
    setIsAuthenticated("auth");
  };

  const login = async (userId, password) => {
    const resp = await authApi.loginUser(userId, password);
    const token = resp?.jwtToken ?? resp?.accessToken;
    if (!token) throw new Error("Login succeeded but no token returned");

    authenticateUser(userId, token);

    const next = searchParams?.get("next");
    router.replace(next || "/dashboard");
  };

  const logout = () => {
    removeFromLocalStorage("authUser");
    setUser(null);
    setIsAuthenticated("unauth");
    router.replace("/login");
  };

  const checkTokenExpired = async () => {
    const existing = getDataFromLocalStorage("authUser");
    if (!existing?.token) {
      logout();
      return;
    }
    try {
      await authApi.getTokenStatus();     // backend /auth/token/validate
      authenticateUser(existing.userId, existing.token);
    } catch {
      // 401 path is also caught by interceptor; still harden here
      logout();
      throw new Error("Session expired");
    }
  };

  // keep-alive every 10 minutes; clears on unmount
  useEffect(() => {
    if (isAuthenticated !== "auth") return;
    const id = window.setInterval(() => {
      checkTokenExpired().catch(() => {/* handled above */});
    }, 10 * 60 * 1000);
    return () => clearInterval(id);
  }, [isAuthenticated]);

  const resetUserPassword = async (newPassword) => {
    await authApi.resetUserPassword(newPassword);
  };

  const value = useMemo(
    () => ({
      isAuthenticated,
      user,
      login,
      logout,
      checkTokenExpired,
      resetUserPassword,
    }),
    [isAuthenticated, user]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export const useAuth = () => {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within an AuthProvider");
  return ctx;
};