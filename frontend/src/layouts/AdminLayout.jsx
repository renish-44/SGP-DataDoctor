import React, { useState } from "react";
import { useLocation } from "react-router-dom";
import { Menu, Moon, ShieldCheck, Sun } from "lucide-react";
import AdminSidebar from "../components/AdminSidebar";
import { useAuth } from "../context/AuthContext";

const ADMIN_TITLES = {
  "/admin/dashboard": "DataDoctor Administration — Overview",
  "/admin/users": "User Management",
  "/admin/login-activity": "Login & Security Monitoring",
  "/admin/activities": "User Activity Monitoring",
  "/admin/datasets": "Dataset Monitoring",
  "/admin/analytics": "System Analytics",
  "/admin/settings": "Admin Profile & System Settings",
};

export default function AdminLayout({ children }) {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const { user, darkMode, toggleDarkMode } = useAuth();
  const { pathname } = useLocation();
  const title = ADMIN_TITLES[pathname] || "DataDoctor Administration";

  return (
    <div className="flex min-h-screen bg-[#F5F7FB] dark:bg-[#0B1326]">
      <AdminSidebar open={sidebarOpen} onClose={() => setSidebarOpen(false)} />
      <div className="flex flex-1 flex-col min-w-0">
        <header className="sticky top-0 z-20 flex h-16 items-center justify-between border-b border-slate-200/80 dark:border-slate-800 bg-white/85 dark:bg-slate-900/85 backdrop-blur-md px-4 sm:px-6">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setSidebarOpen(true)}
              className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800 lg:hidden"
              aria-label="Open admin navigation"
            >
              <Menu className="h-5 w-5" />
            </button>
            <h1 className="text-base sm:text-lg font-bold text-[#101B35] dark:text-white">{title}</h1>
          </div>

          <div className="flex items-center gap-3">
            <button
              onClick={toggleDarkMode}
              className="rounded-xl p-2 text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800"
              title={darkMode ? "Switch to light mode" : "Switch to dark mode"}
            >
              {darkMode ? <Sun className="h-5 w-5 text-amber-400" /> : <Moon className="h-5 w-5" />}
            </button>

            <div className="flex items-center gap-2 rounded-xl border border-slate-200 dark:border-slate-700 px-3 py-1.5">
              <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-[#101B35] text-xs font-bold text-[#06B6D4]">
                <ShieldCheck className="h-4 w-4" />
              </div>
              <div className="hidden sm:block text-left">
                <p className="text-xs font-semibold text-[#101B35] dark:text-white leading-none">{user?.name}</p>
                <p className="text-[10px] font-semibold uppercase tracking-wider text-[#2563EB] mt-0.5">Administrator</p>
              </div>
            </div>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-[1440px] w-full mx-auto">
          {children}
        </main>
      </div>
    </div>
  );
}
