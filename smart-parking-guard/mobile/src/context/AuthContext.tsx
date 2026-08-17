import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import { authApi } from '@api/authApi';
import { authStorage } from '@services/authStorage';
import { registerUnauthorizedHandler } from '@api/axiosClient';
import { websocketService } from '@services/websocketService';
import { User, LoginRequest } from '@types/auth';

interface AuthContextValue {
  user: User | null;
  token: string | null;
  isBootstrapping: boolean;
  isAuthenticated: boolean;
  login: (payload: LoginRequest) => Promise<void>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [isBootstrapping, setIsBootstrapping] = useState(true);

  useEffect(() => {
    (async () => {
      try {
        const [storedToken, storedUser] = await Promise.all([
          authStorage.getToken(),
          authStorage.getUser(),
        ]);
        if (storedToken && storedUser) {
          setToken(storedToken);
          setUser(storedUser);
          websocketService.connect(storedToken);
        }
      } catch (err) {
        console.warn('[auth] bootstrap failed', err);
      } finally {
        setIsBootstrapping(false);
      }
    })();
  }, []);

  useEffect(() => {
    registerUnauthorizedHandler(() => {
      // Token invalid/expired — force sign-out so JWT prep is respected end to end.
      handleLogout();
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const login = useCallback(async (payload: LoginRequest) => {
    const res = await authApi.login(payload);
    await authStorage.setToken(res.token);
    await authStorage.setUser(res.user);
    setToken(res.token);
    setUser(res.user);
    websocketService.connect(res.token);
  }, []);

  const handleLogout = useCallback(async () => {
    websocketService.disconnect();
    await authStorage.clear();
    setToken(null);
    setUser(null);
  }, []);

  const logout = useCallback(async () => {
    try {
      await authApi.logout();
    } catch {
      // Best-effort server-side invalidation; always clear local session.
    }
    await handleLogout();
  }, [handleLogout]);

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      token,
      isBootstrapping,
      isAuthenticated: !!token,
      login,
      logout,
    }),
    [user, token, isBootstrapping, login, logout],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};

export const useAuth = (): AuthContextValue => {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within AuthProvider');
  return ctx;
};
