import React, { useEffect, useState } from "react";
import toast from "react-hot-toast";
import { History } from "lucide-react";
import api from "../services/api";

export default function ActivityHistory() {
  const [logs, setLogs] = useState([]);
  const [actionFilter, setActionFilter] = useState("");
  const [loading, setLoading] = useState(true);

  const loadAudit = async () => {
    setLoading(true);
    try {
      const params = actionFilter ? { action: actionFilter } : {};
      const res = await api.get("/api/audit/", { params });
      setLogs(res.data);
    } catch {
      toast.error("Failed to fetch activity history.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAudit();
  }, [actionFilter]);

  return (
    <div className="space-y-5">
      <div className="card-surface p-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <History className="h-5 w-5 text-[#2563EB]" />
          <h2 className="text-base font-bold text-[#101B35] dark:text-white">Audit &amp; Activity Trail</h2>
        </div>

        <select
          value={actionFilter}
          onChange={(e) => setActionFilter(e.target.value)}
          className="rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
        >
          <option value="">All Actions</option>
          <option value="UPLOAD">Uploads</option>
          <option value="ANALYZE">Analyses</option>
          <option value="CLEAN">Cleaning Jobs</option>
          <option value="REPORT_GENERATE">Reports</option>
          <option value="DRIFT_COMPARE">Drift Checks</option>
          <option value="AI_ASK">AI Queries</option>
          <option value="DELETE">Deletions</option>
        </select>
      </div>

      <div className="card-surface overflow-hidden">
        {loading ? (
          <div className="p-8 text-center text-sm text-slate-400">Loading activity history...</div>
        ) : logs.length === 0 ? (
          <div className="p-8 text-center text-sm text-slate-400">No activity recorded yet.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 dark:divide-slate-800 text-sm">
              <thead className="bg-slate-50 dark:bg-slate-800">
                <tr>
                  <th className="px-4 py-3 text-left text-xs uppercase text-slate-500">Action</th>
                  <th className="px-4 py-3 text-left text-xs uppercase text-slate-500">Dataset</th>
                  <th className="px-4 py-3 text-left text-xs uppercase text-slate-500">Details</th>
                  <th className="px-4 py-3 text-left text-xs uppercase text-slate-500">Timestamp</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {logs.map((item) => (
                  <tr key={item.id}>
                    <td className="px-4 py-3">
                      <span className="rounded-full bg-blue-50 dark:bg-blue-950/60 px-2.5 py-0.5 text-xs font-bold text-[#2563EB]">
                        {item.action}
                      </span>
                    </td>
                    <td className="px-4 py-3 font-medium text-[#101B35] dark:text-white">
                      {item.dataset_name || "—"}
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-600 dark:text-slate-300 font-mono">
                      {JSON.stringify(item.details)}
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-500 whitespace-nowrap">
                      {new Date(item.timestamp).toLocaleString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
