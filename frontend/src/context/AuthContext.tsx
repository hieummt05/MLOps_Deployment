'use client';
import { cancelSession } from '@/lib/api/client';
import { useRouter } from 'next/navigation';
import React, { createContext, useContext, useEffect, useState } from 'react';

interface AuthContextType {
  user: { username: string; role: string } | null;
  login: (token: string, role: string, username: string) => void;
  logout: () => void;
  loading: boolean;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<{ username: string; role: string } | null>(null);
  const [loading, setLoading] = useState(true);
  const router = useRouter();

  const [generation, reset] = useState(0);
  function clearSession() {
    cancelSession();
    for (const key of ['activeProject','activeProjectId','username','role','token'])
      localStorage.removeItem(key);
    setUser(null);
    reset(n=>n+1);
  }

  useEffect(() => {
    const expired = () => {
      clearSession();
      router.replace('/login');
    };
    const changed = (event: StorageEvent) => {
      if (event.key === 'token' || event.key === null) {
        cancelSession();
        setUser(null);
        window.location.replace('/login');
      }
    };
    window.addEventListener('storage',changed);
    window.addEventListener('session-expired',expired);
    const token = localStorage.getItem('token');
    const role = localStorage.getItem('role');
    const username = localStorage.getItem('username');
    if (token && role && username) {
      setUser({ username, role });
    }
    setLoading(false);
    return () => {
      window.removeEventListener('storage',changed);
      window.removeEventListener('session-expired',expired);
    };
  }, [router]);

  useEffect(() => {
    const token = localStorage.getItem("token");
    if (!user || !token) return;
    try {
      const exp = JSON.parse(atob(token.split(".")[1].replace(/-/g,"+").replace(/_/g,"/"))).exp;
      if (!Number.isFinite(exp)) return;
      const timer = setTimeout(() => {
        if (localStorage.token === token) window.dispatchEvent(new Event("session-expired"));
      }, Math.min(2147483647, Math.max(0,exp*1000-Date.now())));
      return () => clearTimeout(timer);
    } catch { /* Opaque tokens are validated by the server. */ }
  }, [user]);

  const login = (token: string, role: string, username: string) => {
    clearSession();
    localStorage.setItem('token', token);
    localStorage.setItem('role', role);
    localStorage.setItem('username', username);
    localStorage.removeItem('activeProject'); // Clear project to land on Universal Hub
    setUser({ username, role });
    router.push('/');
  };

  const logout = () => {
    clearSession();
    router.push('/login');
  };

  return (
    <AuthContext.Provider key={generation} value={{ user, login, logout, loading }}>
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) throw new Error('useAuth must be used within AuthProvider');
  return context;
};
