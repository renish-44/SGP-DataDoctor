import React, { useEffect, useState } from "react";
import toast from "react-hot-toast";
import { Activity } from "lucide-react";
import api from "../../services/api";

const ACTION_OPTIONS = [
  "REGISTER",
  "LOGIN",
  "ADMIN_LOGIN",
  "LOGOUT",
  "UPLOAD",
  "ANALYZE",
  "CLEAN",
  "VISUALIZATION_GENERATE",
  "AI_ASK",
  "REPORT_GENERATE",
  "DRIFT_COMPARE",
  "TIMESERIES_PROFILE",
  "DELETE",
];

export default function ActivityMonitoring() {
  const [logs, setLogs] = useState([]);
  const [users, setUsers] = useState([]);
  const [userIdFilter, setUserIdFilter] = useState("");
  const [actionFilter, setActionFilter] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [page, setPage] = useState(1);
  const [pages, setPages] = useState(1);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get("/api/admin/users?limit=100").then((res) => setUsers(res.data.items || [])).catch(() => {});
  }, []);

  const loadActivities = async (targetPage = page) => {
    setLoading(true);
    try {
      const params = { page: targetPage, limit: 25 };
      if (userIdFilter) params.user_id = userIdFilter;
      if (actionFilter) params.action = actionFilter;
      if (dateFrom) params.date_from = dateFrom;
      if (dateTo) params.date_to = dateTo;
      const res = await api.get("/api/admin/activity-logs", { params });
      setLogs(res.data.items || []);
      setPages(res.data.pages || 1);
      setTotal(res.data.total || 0);
    } catch {
      toast.error("Failed to fetch user activities.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadActivities(page);
  }, [page, userIdFilter, actionFilter, dateFrom, dateTo]);

  return (
    <div className="space-y-6">
      {/* Filters */}
      <div className="card-surface p-4 grid grid-cols-1 gap-3 md:grid-cols-4 items-end">
        <div>
          <label className="text-xs font-semibold text-slate-500">Filter by User</label>
          <select
            value={userIdFilter}
            onChange={(e) => {
              setPage(1);
              setUserIdFilter(e.target.value);
            }}
            className="mt-1 w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
          >
            <option value="">All Users</option>
            {users.map((u) => (
              <option key={u.id} value={u.id}>{u.name} ({u.email})</option>
            ))}
          </select>
        </div>

        <div>
          <label className="text-xs font-semibold text-slate-500">Activity Type</label>
          <select
            value={actionFilter}
            onChange={(e) => {
              setPage(1);
              setActionFilter(e.target.value);
            }}
            className="mt-1 w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
          >
            <option value="">All Activities</option>
            {ACTION_OPTIONS.map((act) => (
              <option key={act} value={act}>{act}</option>
            ))}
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
            className="mt-1 w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
          />
        </div>

        <div>
          <label className="text-xs font-semibold text-slate-500">To Date</label>
          <input
            type="date"
            value={dateTo}
            onChange={(e) => {
              setPage(1);
              setDateTo(e.target.value);
            }}
            className="mt-1 w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
          />
        </div>
      </div>

      {/* Table */}
      <div className="card-surface overflow-hidden">
        {loading ? (
          <div className="p-8 text-center text-sm text-slate-400">Loading activities...</div>
        ) : logs.length === 0 ? (
          <div className="p-8 text-center text-sm text-slate-400">
            <Activity className="mx-auto h-7 w-7 text-slate-300 mb-2" />
            No user activities matched the filters.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 dark:divide-slate-800 text-sm">
              <thead className="bg-slate-50 dark:bg-slate-800">
                <tr>
                  <th className="px-4 py-3 text-left text-xs uppercase text-slate-500">User Name</th>
                  <th className="px-4 py-3 text-left text-xs uppercase text-slate-500">Activity Type</th>
                  <th className="px-4 py-3 text-left text-xs uppercase text-slate-500">Dataset Name</th>
                  <th className="px-4 py-3 text-left text-xs uppercase text-slate-500">Status</th>
                  <th className="px-4 py-3 text-left text-xs uppercase text-slate-500">Timestamp</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {logs.map((a) => (
                  <tr key={a.id}>
                    <td className="px-4 py-3 font-semibold text-[#101B35] dark:text-white">{a.user_name}</td>
                    <td className="px-4 py-3">
                      <span className="rounded-full bg-blue-50 dark:bg-blue-950/60 px-2.5 py-0.5 text-xs font-bold text-[#2563EB]">
                        {a.action}
                      </span>
                      <p className="text-xs text-slate-500 mt-1">{a.description}</p>
                    </td>
                    <td className="px-4 py-3 text-slate-600 dark:text-slate-300">{a.dataset_name || "—"}</td>
                    <td className="px-4 py-3">
                      <span
                        className={`rounded-full px-2 py-0.5 text-xs font-bold uppercase ${
                          a.status === "success" ? "bg-green-100 text-[#16A34A]" : "bg-red-100 text-[#DC2626]"
                        }`}
                      >
                        {a.status}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-500 whitespace-nowrap">
                      {new Date(a.timestamp).toLocaleString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        <div className="flex items-center justify-between border-t border-slate-200 dark:border-slate-800 px-4 py-3 text-xs text-slate-500">
          <span>Page {page} of {pages} ({total} activities)</span>
          <div className="flex gap-2">
            <button disabled={page <= 1} onClick={() => setPage((p) => p - 1)} className="rounded-lg border px-3 py-1 disabled:opacity-40">Prev</button>
            <button disabled={page >= pages} onClick={() => setPage((p) => p + 1)} className="rounded-lg border px-3 py-1 disabled:opacity-40">Next</button>
          </div>
        </div>
      </div>
    </div>
  );
}
