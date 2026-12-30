"use client";

import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import { apiFetch, clearTokens, getAccessToken, setStoredBranch, setTokens } from "@/lib/api";

export interface StaffUser {
  id: string;
  email: string;
  full_name: string;
  phone: string;
  role_code: string;
  branch_id: string | null;
  active_branch_id: string | null;
  mfa_enabled: boolean;
  preferred_locale: string;
  permissions: Record<string, Record<string, boolean>>;
}

export interface BranchItem {
  id: string;
  code: string;
  name_en: string;
  name_kh: string;
  exchange_rate_override: number | null;
}

interface AuthCtx {
  user: StaffUser | null;
  branches: BranchItem[];
  loading: boolean;
  can: (mod: string, action: string) => boolean;
  refreshUser: () => Promise<void>;
  switchBranch: (branchId: string) => Promise<void>;
  signOut: () => Promise<void>;
}

const AuthContext = createContext<AuthCtx>({
  user: null,
  branches: [],
  loading: true,
  can: () => false,
  refreshUser: async () => {},
  switchBranch: async () => {},
  signOut: async () => {},
});

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<StaffUser | null>(null);
  const [branches, setBranches] = useState<BranchItem[]>([]);
  const [loading, setLoading] = useState(true);
  const pathname = usePathname();
  const router = useRouter();

  const loadSession = useCallback(async () => {
    const token = getAccessToken();
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const me = await apiFetch<StaffUser>("/auth/me");
      setUser(me);
      if (me.role_code !== "hq_admin" && me.branch_id) {
        setStoredBranch(me.branch_id);
      } else if (me.active_branch_id) {
        setStoredBranch(me.active_branch_id);
      }
      try {
        const br = await apiFetch<{ items: BranchItem[] }>("/branches");
        setBranches(br.items || []);
      } catch {}
    } catch {
      clearTokens();
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadSession();
  }, [loadSession]);

  useEffect(() => {
    if (loading) return;
    const isLogin = pathname?.endsWith("/login");
    if (!user && !isLogin) {
      router.replace("/login");
    } else if (user && isLogin) {
      router.replace("/dashboard");
    }
  }, [loading, user, pathname, router]);

  const can = useCallback(
    (mod: string, action: string) => {
      if (!user) return false;
      if (user.role_code === "hq_admin") return true;
      return Boolean(user.permissions?.[mod]?.[action]);
    },
    [user]
  );

  const switchBranch = useCallback(async (branchId: string) => {
    const res = await apiFetch<{ access_token: string; active_branch_id: string | null }>("/auth/switch-branch", {
      method: "POST",
      body: JSON.stringify({ branch_id: branchId }),
    });
    setTokens(res.access_token);
    setStoredBranch(branchId);
    await loadSession();
    window.location.reload();
  }, [loadSession]);

  const signOut = useCallback(async () => {
    try {
      await apiFetch("/auth/logout", { method: "POST" });
    } catch {}
    clearTokens();
    setUser(null);
    router.replace("/login");
  }, [router]);

  return (
    <AuthContext.Provider value={{ user, branches, loading, can, refreshUser: loadSession, switchBranch, signOut }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
