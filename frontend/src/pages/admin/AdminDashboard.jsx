import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import toast from "react-hot-toast";
import {
  Activity,
  AlertTriangle,
  Database,
  FileSpreadsheet,
  KeyRound,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  UserCheck,
  Users,
} from "lucide-react";
import StatCard from "../../components/StatCard";
import { useAuth } from "../../context/AuthContext";
import api from "../../services/api";

export default function AdminDashboard() {
  const { user } = useAuth();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .get("/api/admin/dashboard/stats")
      .then((res) => setData(res.data))
      .catch(() => toast.error("Failed to load administrator statistics."))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {[...Array(8)].map((_, i) => (
          <div key={i} className="card-surface h-28 animate-pulse bg-slate-200/60 dark:bg-slate-800/60" />
        ))}
      </div>
    );
  }

  const kpis = data?.kpis || {};

  return (
    <div className="space-y-6">
      {user?.must_change_password && (
        <div className="rounded-2xl border border-amber-300 bg-amber-50 dark:bg-amber-950/40 dark:border-amber-800 p-4 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
          <div className="flex items-start gap-3">
            <KeyRound className="h-5 w-5 text-amber-600 shrink-0 mt-0.5" />
            <div>
              <p className="text-sm font-bold text-amber-900 dark:text-amber-200">
                Security Notice: Default Administrator Password Active
              </p>
              <p className="text-xs text-amber-800 dark:text-amber-300">
                Change the default development administrator password before deploying DataDoctor AI to production.
              </p>
            </div>
          </div>
          <Link
            to="/admin/settings"
            className="inline-flex items-center justify-center rounded-xl bg-amber-600 px-4 py-2 text-xs font-semibold text-white hover:bg-amber-700 shrink-0"
          >
            Change Password
          </Link>
        </div>
      )}

      {/* Banner */}
      <div className="rounded-2xl bg-gradient-to-r from-[#101B35] via-[#182B54] to-[#1E3A8A] p-6 text-white shadow-lg">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <span className="inline-flex items-center gap-1.5 rounded-full bg-white/10 px-3 py-1 text-xs font-semibold text-[#06B6D4]">
              <ShieldCheck className="h-3.5 w-3.5" /> DataDoctor Administration
            </span>
            <h2 className="mt-2 text-2xl font-bold">Platform Operations &amp; Security Command</h2>
            <p className="mt-1 text-sm text-slate-300">
              Live MongoDB telemetry across registered users, authentication logs, datasets, and processing jobs.
            </p>
          </div>
          <div className="flex gap-2">
            <Link
              to="/admin/users"
              className="rounded-xl bg-white/15 px-4 py-2 text-xs font-semibold text-white hover:bg-white/25 transition"
            >
              Manage Users
            </Link>
            <Link
              to="/admin/analytics"
              className="rounded-xl bg-[#06B6D4] px-4 py-2 text-xs font-semibold text-[#101B35] hover:bg-cyan-300 transition"
            >
              System Analytics
            </Link>
          </div>
        </div>
      </div>

      {/* 8 KPI Cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          title="Total Registered Users"
          value={kpis.total_registered_users ?? 0}
          subtitle={`${kpis.inactive_users ?? 0} inactive`}
          icon={Users}
          tone="blue"
        />
        <StatCard
          title="Active Users"
          value={kpis.active_users ?? 0}
          icon={UserCheck}
          tone="green"
        />
        <StatCard
          title="Total Datasets Uploaded"
          value={kpis.total_datasets_uploaded ?? 0}
          icon={Database}
          tone="cyan"
        />
        <StatCard
          title="Total Datasets Analyzed"
          value={kpis.total_datasets_analyzed ?? 0}
          icon={Activity}
          tone="blue"
        />
        <StatCard
          title="Total Cleaning Operations"
          value={kpis.total_cleaning_operations ?? 0}
          icon={Sparkles}
          tone="green"
        />
        <StatCard
          title="Total Login Attempts"
          value={kpis.total_login_attempts ?? 0}
          subtitle={`${kpis.successful_logins ?? 0} successful`}
          icon={ShieldCheck}
          tone="navy"
        />
        <StatCard
          title="Failed Login Attempts"
          value={kpis.failed_login_attempts ?? 0}
          subtitle={`${kpis.suspicious_login_attempts ?? 0} suspicious`}
          icon={ShieldAlert}
          tone={kpis.failed_login_attempts > 0 ? "red" : "green"}
        />
        <StatCard
          title="Total Reports Generated"
          value={kpis.total_reports_generated ?? 0}
          icon={FileSpreadsheet}
          tone="amber"
        />
      </div>

      {/* Recent Tables */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="card-surface p-5">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-bold text-[#101B35] dark:text-white">Recent Registered Users</h3>
            <Link to="/admin/users" className="text-xs font-semibold text-[#2563EB] hover:underline">View all</Link>
          </div>
          <div className="divide-y divide-slate-100 dark:divide-slate-800">
            {(data?.recent_users || []).length === 0 ? (
              <p className="py-6 text-center text-xs text-slate-400">No users registered yet.</p>
            ) : (
              data.recent_users.map((u) => (
                <div key={u.id} className="py-2.5 flex items-center justify-between gap-2">
                  <div className="min-w-0">
                    <p className="truncate text-sm font-semibold text-[#101B35] dark:text-white">{u.name}</p>
                    <p className="truncate text-xs text-slate-500">{u.email}</p>
                  </div>
                  <span
                    className={`rounded-full px-2 py-0.5 text-[11px] font-bold uppercase ${
                      u.account_status === "active"
                        ? "bg-green-100 text-[#16A34A]"
                        : "bg-red-100 text-[#DC2626]"
                    }`}
                  >
                    {u.account_status}
                  </span>
                </div>
              ))
            )}
          </div>
        </div>

        <div className="card-surface p-5">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-bold text-[#101B35] dark:text-white">Recent Login Events</h3>
            <Link to="/admin/login-activity" className="text-xs font-semibold text-[#2563EB] hover:underline">Monitor</Link>
          </div>
          <div className="divide-y divide-slate-100 dark:divide-slate-800">
            {(data?.recent_logins || []).length === 0 ? (
              <p className="py-6 text-center text-xs text-slate-400">No login events recorded yet.</p>
            ) : (
              data.recent_logins.map((l) => (
                <div key={l.id} className="py-2.5 flex items-center justify-between gap-2">
                  <div className="min-w-0">
                    <p className="truncate text-sm font-medium text-[#101B35] dark:text-white">{l.email}</p>
                    <p className="text-[11px] text-slate-500">
                      {l.browser} &bull; {new Date(l.timestamp).toLocaleString()}
                    </p>
                  </div>
                  <span
                    className={`rounded-full px-2 py-0.5 text-[11px] font-bold uppercase shrink-0 ${
                      l.status === "success"
                        ? "bg-green-100 text-[#16A34A]"
                        : l.status === "suspicious"
                        ? "bg-orange-100 text-orange-700"
                        : "bg-red-100 text-[#DC2626]"
                    }`}
                  >
                    {l.status}
                  </span>
                </div>
              ))
            )}
          </div>
        </div>

        <div className="card-surface p-5">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-bold text-[#101B35] dark:text-white">Recent User Activities</h3>
            <Link to="/admin/activities" className="text-xs font-semibold text-[#2563EB] hover:underline">View log</Link>
          </div>
          <div className="divide-y divide-slate-100 dark:divide-slate-800">
            {(data?.recent_activities || []).length === 0 ? (
              <p className="py-6 text-center text-xs text-slate-400">No activities recorded yet.</p>
            ) : (
              data.recent_activities.map((a) => (
                <div key={a.id} className="py-2.5">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-bold text-[#2563EB]">{a.action}</span>
                    <span className="text-[11px] text-slate-400">{new Date(a.timestamp).toLocaleTimeString()}</span>
                  </div>
                  <p className="truncate text-xs text-slate-600 dark:text-slate-300 mt-0.5">
                    <strong>{a.user_name}</strong> — {a.description}
                  </p>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
