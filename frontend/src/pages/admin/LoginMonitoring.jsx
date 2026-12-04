import React, { useEffect, useState } from "react";
import toast from "react-hot-toast";
import { AlertTriangle, CheckCircle2, ShieldAlert, ShieldCheck, XCircle } from "lucide-react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import ChartCard from "../../components/ChartCard";
import StatCard from "../../components/StatCard";
import api from "../../services/api";

const STATUS_BADGE = {
  success: { label: "Successful", cls: "bg-green-100 text-[#16A34A]" },
  failed: { label: "Failed", cls: "bg-red-100 text-[#DC2626]" },
  suspicious: { label: "Suspicious", cls: "bg-orange-100 text-orange-700" },
};

export default function LoginMonitoring() {
  const [logs, setLogs] = useState([]);
  const [stats, setStats] = useState(null);
  const [page, setPage] = useState(1);
  const [pages, setPages] = useState(1);
  const [total, setTotal] = useState(0);
  const [statusFilter, setStatusFilter] = useState("");
  const [emailFilter, setEmailFilter] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [loading, setLoading] = useState(true);

  const loadData = async (targetPage = page) => {
    setLoading(true);
    try {
      const params = { page: targetPage, limit: 20 };
      if (statusFilter) params.status = statusFilter;
      if (emailFilter.trim()) params.email = emailFilter.trim();
      if (dateFrom) params.date_from = dateFrom;

      const [logsRes, statsRes] = await Promise.all([
        api.get("/api/admin/login-logs", { params }),
        api.get("/api/admin/login-logs/stats"),
      ]);
      setLogs(logsRes.data.items || []);
      setPages(logsRes.data.pages || 1);
      setTotal(logsRes.data.total || 0);
      setStats(statsRes.data);
    } catch {
      toast.error("Failed to fetch login monitoring logs.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData(page);
  }, [page, statusFilter, dateFrom]);

  return (
    <div className="space-y-6">
      {/* KPIs */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard title="Total Login Attempts" value={stats?.total_attempts ?? 0} icon={ShieldCheck} tone="navy" />
        <StatCard title="Successful Logins" value={stats?.successful_attempts ?? 0} icon={CheckCircle2} tone="green" />
        <StatCard title="Failed Logins" value={stats?.failed_attempts ?? 0} icon={XCircle} tone="red" />
        <StatCard title="Suspicious Attempts" value={stats?.suspicious_attempts ?? 0} icon={ShieldAlert} tone="amber" />
      </div>

      {/* Suspicious Accounts Alert */}
      {stats?.suspicious_accounts?.length > 0 && (
        <div className="rounded-2xl border border-orange-300 bg-orange-50 dark:bg-orange-950/30 dark:border-orange-800 p-4">
          <div className="flex items-center gap-2 text-sm font-bold text-orange-800 dark:text-orange-200">
            <AlertTriangle className="h-4 w-4" /> Repeated Failed Login Alerts
          </div>
          <div className="mt-2 flex flex-wrap gap-2">
            {stats.suspicious_accounts.map((acc) => (
              <span key={acc.email} className="rounded-lg bg-white dark:bg-slate-900 px-3 py-1 text-xs font-medium border border-orange-200">
                <strong>{acc.email}</strong>: {acc.failed_attempts} failed attempts
              </span>
            ))}
          </div>
        </div>
      )}

      {/* Daily Chart */}
      {stats?.daily_series?.length > 0 && (
        <ChartCard title="Login Activity by Date" subtitle="Successful vs Failed vs Suspicious attempts">
          <ResponsiveContainer width="100%" height={240}>
            <BarChart data={stats.daily_series}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
              <XAxis dataKey="date" tick={{ fontSize: 11 }} />
              <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
              <Tooltip />
              <Bar dataKey="success" name="Successful" fill="#16A34A" stackId="a" />
              <Bar dataKey="failed" name="Failed" fill="#DC2626" stackId="a" />
              <Bar dataKey="suspicious" name="Suspicious" fill="#F59E0B" stackId="a" />
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>
      )}

      {/* Filters */}
      <div className="card-surface p-4 flex flex-wrap gap-3 items-end">
        <div className="flex-1 min-w-[200px]">
          <label className="text-xs font-semibold text-slate-500">Email</label>
          <input
            type="text"
            value={emailFilter}
            onChange={(e) => setEmailFilter(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && loadData(1)}
            placeholder="Filter by email..."
            className="mt-1 w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
          />
        </div>

        <div>
          <label className="text-xs font-semibold text-slate-500">Login Status</label>
          <select
            value={statusFilter}
            onChange={(e) => {
              setPage(1);
              setStatusFilter(e.target.value);
            }}
            className="mt-1 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
          >
            <option value="">All Statuses</option>
            <option value="success">Successful</option>
            <option value="failed">Failed</option>
            <option value="suspicious">Suspicious</option>
          </select>
        </div>

        <div>
          <label className="text-xs font-semibold text-slate-500">From Date</label>
          <input
            type="date"
            value={dateFrom}
            onChange={(e) => {
              setPage(1);
              setDateFrom(e.target.value);
            }}
            className="mt-1 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
          />
        </div>

        <button
          onClick={() => {
            setPage(1);
            loadData(1);
          }}
          className="rounded-xl bg-[#2563EB] px-4 py-2 text-sm font-semibold text-white hover:bg-blue-700"
        >
          Apply
        </button>
      </div>

      {/* Table */}
      <div className="card-surface overflow-hidden">
        {loading ? (
          <div className="p-8 text-center text-sm text-slate-400">Loading login activity...</div>
        ) : logs.length === 0 ? (
          <div className="p-8 text-center text-sm text-slate-400">No login records found.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 dark:divide-slate-800 text-sm">
              <thead className="bg-slate-50 dark:bg-slate-800">
                <tr>
                  <th className="px-4 py-3 text-left text-xs uppercase text-slate-500">Email</th>
                  <th className="px-4 py-3 text-left text-xs uppercase text-slate-500">Login Status</th>
                  <th className="px-4 py-3 text-left text-xs uppercase text-slate-500">Browser</th>
                  <th className="px-4 py-3 text-left text-xs uppercase text-slate-500">Device</th>
                  <th className="px-4 py-3 text-left text-xs uppercase text-slate-500">Timestamp</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {logs.map((l) => {
                  const badge = STATUS_BADGE[l.status] || STATUS_BADGE.failed;
                  return (
                    <tr key={l.id}>
                      <td className="px-4 py-3">
                        <p className="font-medium text-[#101B35] dark:text-white">{l.email}</p>
                        <p className="text-[11px] text-slate-400">{l.event_type} &bull; IP: {l.ip_address}</p>
                      </td>
                      <td className="px-4 py-3">
                        <span className={`inline-block rounded-full px-2.5 py-0.5 text-xs font-bold ${badge.cls}`}>
                          {badge.label}
                        </span>
                      </td>
                      <td className="px-4 py-3 text-slate-600 dark:text-slate-300">{l.browser}</td>
                      <td className="px-4 py-3 text-slate-600 dark:text-slate-300">{l.device}</td>
                      <td className="px-4 py-3 text-xs text-slate-500 whitespace-nowrap">
                        {new Date(l.timestamp).toLocaleString()}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}

        <div className="flex items-center justify-between border-t border-slate-200 dark:border-slate-800 px-4 py-3 text-xs text-slate-500">
          <span>Page {page} of {pages} ({total} events)</span>
          <div className="flex gap-2">
            <button disabled={page <= 1} onClick={() => setPage((p) => p - 1)} className="rounded-lg border px-3 py-1 disabled:opacity-40">Prev</button>
            <button disabled={page >= pages} onClick={() => setPage((p) => p + 1)} className="rounded-lg border px-3 py-1 disabled:opacity-40">Next</button>
          </div>
        </div>
      </div>
    </div>
  );
}
