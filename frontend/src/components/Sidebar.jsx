import React from "react";
import { NavLink } from "react-router-dom";
import {
  Activity,
  BarChart3,
  Bot,
  Cpu,
  Database,
  FileSpreadsheet,
  GitCompare,
  History,
  LayoutDashboard,
  Settings,
  ShieldCheck,
  Sparkles,
  TrendingUp,
  UploadCloud,
  X,
} from "lucide-react";
import Logo from "./Logo";

const NAV_ITEMS = [
  { label: "Dashboard", path: "/dashboard", icon: LayoutDashboard },
  { label: "Upload Dataset", path: "/upload", icon: UploadCloud },
  { label: "My Datasets", path: "/datasets", icon: Database },
  { label: "Data Analysis", path: "/analysis", icon: Activity },
  { label: "Data Quality", path: "/quality", icon: ShieldCheck },
  { label: "Data Cleaning", path: "/cleaning", icon: Sparkles },
  { label: "Visualizations", path: "/visualizations", icon: BarChart3 },
  { label: "AI Assistant", path: "/ai-assistant", icon: Bot },
  { label: "Drift Detection", path: "/drift", icon: GitCompare },
  { label: "Time-Series Analysis", path: "/time-series", icon: TrendingUp },
  { label: "ML Diagnostics", path: "/ml-diagnostics", icon: Cpu },
  { label: "Reports", path: "/reports", icon: FileSpreadsheet },
  { label: "Activity History", path: "/history", icon: History },
  { label: "Settings", path: "/settings", icon: Settings },
];

export default function Sidebar({ open, onClose }) {
  return (
    <>
      {open && (
        <div
          className="fixed inset-0 z-30 bg-slate-900/50 backdrop-blur-sm lg:hidden"
          onClick={onClose}
        />
      )}
      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-72 flex-col bg-[#101B35] text-white transition-transform duration-200 lg:static lg:translate-x-0 ${
          open ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="flex items-center justify-between border-b border-white/10 px-5 py-4">
          <Logo lightText />
          <button
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-300 hover:bg-white/10 lg:hidden"
            aria-label="Close navigation"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
          {NAV_ITEMS.map(({ label, path, icon: Icon }) => (
            <NavLink
              key={path}
              to={path}
              onClick={onClose}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition-all ${
                  isActive
                    ? "bg-gradient-to-r from-[#2563EB] to-[#06B6D4] text-white shadow-md shadow-blue-900/30"
                    : "text-slate-300 hover:bg-white/10 hover:text-white"
                }`
              }
            >
              <Icon className="h-4 w-4 shrink-0" />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="border-t border-white/10 px-4 py-3 text-[11px] text-slate-400">
          DataDoctor AI v1.0 &bull; Metadata-Safe Analytics
        </div>
      </aside>
    </>
  );
}
