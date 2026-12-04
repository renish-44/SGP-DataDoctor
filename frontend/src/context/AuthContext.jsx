import React, { createContext, useContext, useEffect, useState } from "react";
import api from "../services/api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try {
      const cached = localStorage.getItem("datadoctor_user");
      return cached ? JSON.parse(cached) : null;
    } catch {
      return null;
    }
  });
  const [loading, setLoading] = useState(true);
  const [darkMode, setDarkMode] = useState(() => localStorage.getItem("datadoctor_theme") === "dark");

  useEffect(() => {
    const root = document.documentElement;
    if (darkMode) {
      root.classList.add("dark");
      localStorage.setItem("datadoctor_theme", "dark");
    } else {
      root.classList.remove("dark");
      localStorage.setItem("datadoctor_theme", "light");
    }
  }, [darkMode]);

  useEffect(() => {
    const token = localStorage.getItem("datadoctor_token");
    if (!token) {
      setLoading(false);
      return;
    }
    api
      .get("/api/auth/me")
      .then((res) => {
        setUser(res.data);
        localStorage.setItem("datadoctor_user", JSON.stringify(res.data));
      })
      .catch(() => {
        localStorage.removeItem("datadoctor_token");
        localStorage.removeItem("datadoctor_user");
        setUser(null);
      })
      .finally(() => setLoading(false));
  }, []);

  const login = async (email, password) => {
    const res = await api.post("/api/auth/login", { email, password });
    localStorage.setItem("datadoctor_token", res.data.access_token);
    localStorage.setItem("datadoctor_user", JSON.stringify(res.data.user));
    setUser(res.data.user);
    return res.data.user;
  };

  const adminLogin = async (email, password) => {
    const res = await api.post("/api/auth/admin/login", { email, password });
    localStorage.setItem("datadoctor_token", res.data.access_token);
    localStorage.setItem("datadoctor_user", JSON.stringify(res.data.user));
    setUser(res.data.user);
    return res.data.user;
  };

  const register = async (payload) => {
    const res = await api.post("/api/auth/register", payload);
    localStorage.setItem("datadoctor_token", res.data.access_token);
    localStorage.setItem("datadoctor_user", JSON.stringify(res.data.user));
    setUser(res.data.user);
    return res.data.user;
  };

  const logout = async () => {
    try {
      await api.post("/api/auth/logout");
    } catch {
      // ignore stateless logout errors
    } finally {
      localStorage.removeItem("datadoctor_token");
      localStorage.removeItem("datadoctor_user");
      setUser(null);
    }
  };

  const refreshUser = async () => {
    const res = await api.get("/api/auth/me");
    setUser(res.data);
    localStorage.setItem("datadoctor_user", JSON.stringify(res.data));
    return res.data;
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        darkMode,
        toggleDarkMode: () => setDarkMode((d) => !d),
        login,
        adminLogin,
        register,
        logout,
        refreshUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => useContext(AuthContext);
