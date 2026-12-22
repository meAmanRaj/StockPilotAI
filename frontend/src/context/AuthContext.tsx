import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { apiClient } from "../api/client";
import type { UserResponse, WorkspaceResponse } from "../types/api";

interface AuthContextValue {
  token: string | null;
  user: UserResponse | null;
  workspace: WorkspaceResponse | null;
  loading: boolean;
  isAdmin: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (workspaceName: string, fullName: string, email: string, password: string) => Promise<void>;
  tryDemo: (role?: "admin" | "employee") => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

const TOKEN_STORAGE_KEY = "stockpilot_jwt_token";
const WORKSPACE_STORAGE_KEY = "stockpilot_workspace_meta";

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [token, setToken] = useState<string | null>(() => sessionStorage.getItem(TOKEN_STORAGE_KEY));
  const [user, setUser] = useState<UserResponse | null>(null);
  const [workspace, setWorkspace] = useState<WorkspaceResponse | null>(() => {
    const raw = sessionStorage.getItem(WORKSPACE_STORAGE_KEY);
    if (!raw) return null;
    try {
      return JSON.parse(raw) as WorkspaceResponse;
    } catch {
      return null;
    }
  });
  const [loading, setLoading] = useState<boolean>(Boolean(sessionStorage.getItem(TOKEN_STORAGE_KEY)));

  const persistSession = useCallback(
    (newToken: string, newUser: UserResponse, newWorkspace?: WorkspaceResponse | null) => {
      sessionStorage.setItem(TOKEN_STORAGE_KEY, newToken);
      setToken(newToken);
      setUser(newUser);
      if (newWorkspace) {
        sessionStorage.setItem(WORKSPACE_STORAGE_KEY, JSON.stringify(newWorkspace));
        setWorkspace(newWorkspace);
      }
    },
    []
  );

  const logout = useCallback(() => {
    sessionStorage.removeItem(TOKEN_STORAGE_KEY);
    sessionStorage.removeItem(WORKSPACE_STORAGE_KEY);
    setToken(null);
    setUser(null);
    setWorkspace(null);
  }, []);

  useEffect(() => {
    let active = true;
    async function hydrate() {
      if (!token) {
        setLoading(false);
        return;
      }
      try {
        const me = await apiClient.getMe(token);
        if (active) {
          setUser(me);
        }
      } catch {
        if (active) {
          logout();
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }
    hydrate();
    return () => {
      active = false;
    };
  }, [token, logout]);

  const login = useCallback(
    async (email: string, password: string) => {
      const res = await apiClient.login({ email, password });
      persistSession(res.access_token, res.user, res.workspace);
    },
    [persistSession]
  );

  const register = useCallback(
    async (workspaceName: string, fullName: string, email: string, password: string) => {
      const res = await apiClient.register({
        workspace_name: workspaceName,
        full_name: fullName,
        email,
        password,
      });
      persistSession(res.access_token, res.user, res.workspace);
    },
    [persistSession]
  );

  const tryDemo = useCallback(
    async (role: "admin" | "employee" = "admin") => {
      const demo = await apiClient.seedDemo();
      const email = role === "admin" ? demo.admin_email : demo.employee_email;
      const res = await apiClient.login({ email, password: demo.demo_password });
      persistSession(res.access_token, res.user, res.workspace);
    },
    [persistSession]
  );

  return (
    <AuthContext.Provider
      value={{
        token,
        user,
        workspace,
        loading,
        isAdmin: user?.role === "admin",
        login,
        register,
        tryDemo,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside an AuthProvider");
  }
  return ctx;
}
