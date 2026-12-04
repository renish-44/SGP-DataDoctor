import React, { useEffect, useState } from "react";
import toast from "react-hot-toast";
import { Database, Eye, Search, Trash2, X } from "lucide-react";
import api from "../../services/api";

export default function DatasetMonitoring() {
  const [datasets, setDatasets] = useState([]);
  const [q, setQ] = useState("");
  const [formatFilter, setFormatFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [page, setPage] = useState(1);
  const [pages, setPages] = useState(1);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [selectedMeta, setSelectedMeta] = useState(null);

  const loadDatasets = async (targetPage = page) => {
    setLoading(true);
    try {
      const params = { page: targetPage, limit: 20 };
      if (q.trim()) params.q = q.trim();
      if (formatFilter) params.format = formatFilter;
      if (statusFilter) params.status = statusFilter;
      const res = await api.get("/api/admin/datasets", { params });
      setDatasets(res.data.items || []);
      setPages(res.data.pages || 1);
      setTotal(res.data.total || 0);
    } catch {
      toast.error("Failed to fetch datasets.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDatasets(page);
  }, [page, formatFilter, statusFilter]);

  const handleDelete = async (ds) => {
    if (!window.confirm(`Delete dataset '${ds.dataset_name}' owned by ${ds.uploaded_by_email}?`)) return;
    try {
      await api.delete(`/api/admin/datasets/${ds.id}`);
      toast.success("Dataset deleted.");
      if (selectedMeta?.id === ds.id) setSelectedMeta(null);
      loadDatasets(page);
    } catch (err) {
      toast.error(err?.response?.data?.detail || "Could not delete dataset.");
    }
  };

  return (
    <div className="space-y-6">
      <div className="card-surface p-4 flex flex-wrap gap-3 items-center justify-between">
        <div className="flex flex-1 min-w-[240px] gap-2">
          <div className="relative flex-1 max-w-md">
            <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input
              type="text"
              value={q}
              onChange={(e) => setQ(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter") {
                  setPage(1);
                  loadDatasets(1);
                }
              }}
              placeholder="Search dataset or owner email..."
              className="w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 pl-9 pr-3 py-2 text-sm"
            />
          </div>
          <button
            onClick={() => {
              setPage(1);
              loadDatasets(1);
            }}
            className="rounded-xl bg-[#2563EB] px-4 py-2 text-sm font-semibold text-white hover:bg-blue-700"
          >
            Search
          </button>
        </div>

        <div className="flex gap-2">
          <select
            value={formatFilter}
            onChange={(e) => {
              setPage(1);
              setFormatFilter(e.target.value);
            }}
            className="rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
          >
            <option value="">All Formats</option>
            <option value="csv">CSV</option>
            <option value="xlsx">XLSX</option>
            <option value="xls">XLS</option>
            <option value="json">JSON</option>
          </select>
          <select
            value={statusFilter}
            onChange={(e) => {
              setPage(1);
              setStatusFilter(e.target.value);
            }}
            className="rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
          >
            <option value="">All Analysis Status</option>
            <option value="completed">Completed</option>
            <option value="pending">Pending</option>
          </select>
        </div>
      </div>

      <div className="card-surface overflow-hidden">
        {loading ? (
          <div className="p-8 text-center text-sm text-slate-400">Loading dataset metadata...</div>
        ) : datasets.length === 0 ? (
          <div className="p-10 text-center text-sm text-slate-400">
            <Database className="mx-auto h-7 w-7 text-slate-300 mb-2" />
            No datasets uploaded yet.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 dark:divide-slate-800 text-sm">
              <thead className="bg-slate-50 dark:bg-slate-800">
                <tr>
                  <th className="px-4 py-3 text-left text-xs uppercase text-slate-500">Dataset Name</th>
                  <th className="px-4 py-3 text-left text-xs uppercase text-slate-500">Uploaded By</th>
                  <th className="px-4 py-3 text-left text-xs uppercase text-slate-500">File Format</th>
                  <th className="px-4 py-3 text-left text-xs uppercase text-slate-500">Total Rows</th>
                  <th className="px-4 py-3 text-left text-xs uppercase text-slate-500">Total Columns</th>
                  <th className="px-4 py-3 text-left text-xs uppercase text-slate-500">Upload Date</th>
                  <th className="px-4 py-3 text-left text-xs uppercase text-slate-500">Analysis Status</th>
                  <th className="px-4 py-3 text-right text-xs uppercase text-slate-500">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {datasets.map((ds) => (
                  <tr key={ds.id} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/40">
                    <td className="px-4 py-3 font-semibold text-[#101B35] dark:text-white">{ds.dataset_name}</td>
                    <td className="px-4 py-3">
                      <p className="text-xs font-semibold text-[#101B35] dark:text-white">{ds.uploaded_by_name}</p>
                      <p className="text-[11px] text-slate-500">{ds.uploaded_by_email}</p>
                    </td>
                    <td className="px-4 py-3 uppercase text-xs font-bold">{ds.file_format}</td>
                    <td className="px-4 py-3">{ds.total_rows.toLocaleString()}</td>
                    <td className="px-4 py-3">{ds.total_columns}</td>
                    <td className="px-4 py-3 text-xs text-slate-500">
                      {new Date(ds.uploaded_at).toLocaleDateString()}
                    </td>
                    <td className="px-4 py-3">
                      <span
                        className={`rounded-full px-2.5 py-0.5 text-xs font-bold uppercase ${
                          ds.analysis_status === "completed"
                            ? "bg-green-100 text-[#16A34A]"
                            : "bg-amber-100 text-[#B45309]"
                        }`}
                      >
                        {ds.analysis_status}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-right">
                      <div className="inline-flex gap-1.5">
                        <button
                          onClick={() => setSelectedMeta(ds)}
                          title="Inspect Metadata"
                          className="rounded-lg p-1.5 text-[#2563EB] hover:bg-blue-50"
                        >
                          <Eye className="h-4 w-4" />
                        </button>
                        <button
                          onClick={() => handleDelete(ds)}
                          title="Delete Dataset"
                          className="rounded-lg p-1.5 text-[#DC2626] hover:bg-red-50"
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        <div className="flex items-center justify-between border-t border-slate-200 dark:border-slate-800 px-4 py-3 text-xs text-slate-500">
          <span>Page {page} of {pages} ({total} datasets)</span>
          <div className="flex gap-2">
            <button disabled={page <= 1} onClick={() => setPage((p) => p - 1)} className="rounded-lg border px-3 py-1 disabled:opacity-40">Prev</button>
            <button disabled={page >= pages} onClick={() => setPage((p) => p + 1)} className="rounded-lg border px-3 py-1 disabled:opacity-40">Next</button>
          </div>
        </div>
      </div>

      {/* Metadata Modal (Privacy-safe: no raw rows) */}
      {selectedMeta && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-4">
          <div className="w-full max-w-lg rounded-2xl bg-white dark:bg-slate-900 p-6 shadow-2xl border border-slate-200 dark:border-slate-800 space-y-4">
            <div className="flex items-start justify-between">
              <div>
                <h3 className="text-base font-bold text-[#101B35] dark:text-white">{selectedMeta.dataset_name}</h3>
                <p className="text-xs text-slate-500">Metadata Inspection (Raw rows remain private)</p>
              </div>
              <button onClick={() => setSelectedMeta(null)} className="rounded-lg p-1 text-slate-400 hover:bg-slate-100">
                <X className="h-5 w-5" />
              </button>
            </div>

            <div className="grid grid-cols-2 gap-3 text-xs">
              <div className="rounded-xl bg-slate-50 dark:bg-slate-800 p-3">
                <p className="text-slate-500">Owner</p>
                <p className="font-semibold mt-1">{selectedMeta.uploaded_by_name}</p>
                <p className="text-slate-400">{selectedMeta.uploaded_by_email}</p>
              </div>
              <div className="rounded-xl bg-slate-50 dark:bg-slate-800 p-3">
                <p className="text-slate-500">Quality Score</p>
                <p className="text-lg font-bold mt-1">
                  {selectedMeta.quality_score != null ? `${selectedMeta.quality_score}/100` : "Not analyzed"}
                </p>
                <p className="text-slate-400">{selectedMeta.issues_count} issue(s)</p>
              </div>
              <div className="rounded-xl bg-slate-50 dark:bg-slate-800 p-3">
                <p className="text-slate-500">Processing Status</p>
                <p className="font-semibold mt-1">Analysis: {selectedMeta.analysis_status}</p>
                <p className="text-slate-400">Cleaning: {selectedMeta.cleaning_status}</p>
              </div>
              <div className="rounded-xl bg-slate-50 dark:bg-slate-800 p-3">
                <p className="text-slate-500">File Metrics</p>
                <p className="font-semibold mt-1">
                  {selectedMeta.total_rows.toLocaleString()} × {selectedMeta.total_columns}
                </p>
                <p className="text-slate-400">{(selectedMeta.file_size_bytes / 1024).toFixed(1)} KB</p>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
