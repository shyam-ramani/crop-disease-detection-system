import { useCallback, useEffect, useMemo, useState } from "react";
import { setAccessToken } from "../services/api.js";
import { authService } from "../services/auth.service.js";
import { clearAllFarmerCache } from "../utils/rural-cache.js";
import { AuthContext } from "./auth-context.js";

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [isLoading, setIsLoading] = useState(true);

  const refreshUser = useCallback(async () => {
    const restoredUser = await authService.restoreSession();
    setUser(restoredUser);
    return restoredUser;
  }, []);

  useEffect(() => {
    let mounted = true;
    authService
      .restoreSession()
      .then((restoredUser) => {
        if (mounted) {
          setUser(restoredUser);
        }
      })
      .catch(() => {
        if (mounted) {
          setAccessToken(null);
          setUser(null);
        }
      })
      .finally(() => {
        if (mounted) {
          setIsLoading(false);
        }
      });

    return () => {
      mounted = false;
    };
  }, []);

  const login = useCallback(async (credentials) => {
    const data = await authService.login(credentials);
    setUser(data.user);
    return data.user;
  }, []);

  const register = useCallback(async (payload) => {
    const data = await authService.register(payload);
    setUser(data.user);
    return data.user;
  }, []);

  const logout = useCallback(async () => {
    await authService.logout();
    clearAllFarmerCache();
    setUser(null);
  }, []);

  const value = useMemo(
    () => ({
      user,
      isAuthenticated: Boolean(user),
      isLoading,
      login,
      register,
      logout,
      refreshUser,
      setUser,
    }),
    [user, isLoading, login, register, logout, refreshUser],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
