import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import toast from "react-hot-toast";
import { Activity, Download, Eye, Search, Sparkles, Trash2 } from "lucide-react";
import DataTable from "../components/DataTable";
import api, { downloadWithAuth } from "../services/api";

export default function MyDatasets() {
  const [datasets, setDatasets] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [formatFilter, setFormatFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [previewData, setPreviewData] = useState(null);

  const fetchDatasets = async () => {
    setLoading(true);
    try {
      const params = {};
      if (search.trim()) params.q = search.trim();
      if (formatFilter) params.format = formatFilter;
      if (statusFilter) params.status = statusFilter;
      const res = await api.get("/api/datasets/", { params });
      setDatasets(res.data);
    } catch {
      toast.error("Could not load datasets.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDatasets();
  }, [formatFilter, statusFilter]);

  const handlePreview = async (ds) => {
    try {
      const res = await api.get(`/api/datasets/${ds.id}/preview?limit=30`);
      setPreviewData({ ...res.data, name: ds.original_filename });
    } catch {
      toast.error("Failed to preview dataset.");
    }
  };

  const handleDelete = async (ds) => {
    if (!window.confirm(`Delete '${ds.original_filename}' and its analysis/cleaning history?`)) return;
    try {
      await api.delete(`/api/datasets/${ds.id}`);
      toast.success("Dataset deleted.");
      if (previewData?.dataset_id === ds.id) setPreviewData(null);
      fetchDatasets();
    } catch {
      toast.error("Failed to delete dataset.");
    }
  };

  return (
    <div className="space-y-6">
      {/* Filters */}
      <div className="card-surface p-4 flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
        <div className="flex flex-1 items-center gap-2">
          <div className="relative flex-1 max-w-md">
            <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && fetchDatasets()}
              placeholder="Search datasets by filename..."
              className="w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 pl-9 pr-3 py-2 text-sm"
            />
          </div>
          <button
            onClick={fetchDatasets}
            className="rounded-xl bg-[#2563EB] px-4 py-2 text-sm font-semibold text-white hover:bg-blue-700"
          >
            Search
          </button>
        </div>

        <div className="flex flex-wrap gap-2">
          <select
            value={formatFilter}
            onChange={(e) => setFormatFilter(e.target.value)}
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
            onChange={(e) => setStatusFilter(e.target.value)}
            className="rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
          >
            <option value="">All Analysis Status</option>
            <option value="completed">Analyzed</option>
            <option value="pending">Pending</option>
          </select>
        </div>
      </div>

      {/* Dataset List */}
      <div className="card-surface overflow-hidden">
        {loading ? (
          <div className="p-8 text-center text-sm text-slate-500">Loading datasets...</div>
        ) : datasets.length === 0 ? (
          <div className="p-10 text-center">
            <p className="text-sm text-slate-500">No datasets found.</p>
            <Link to="/upload" className="mt-3 inline-block text-sm font-semibold text-[#2563EB] hover:underline">
              Upload your first dataset →
            </Link>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 dark:divide-slate-800 text-sm">
              <thead className="bg-slate-50 dark:bg-slate-800/70">
                <tr>
                  <th className="px-4 py-3 text-left text-xs font-semibold uppercase text-slate-500">Dataset</th>
                  <th className="px-4 py-3 text-left text-xs font-semibold uppercase text-slate-500">Shape</th>
                  <th className="px-4 py-3 text-left text-xs font-semibold uppercase text-slate-500">Format</th>
                  <th className="px-4 py-3 text-left text-xs font-semibold uppercase text-slate-500">Quality Score</th>
                  <th className="px-4 py-3 text-left text-xs font-semibold uppercase text-slate-500">Cleaning</th>
                  <th className="px-4 py-3 text-right text-xs font-semibold uppercase text-slate-500">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {datasets.map((ds) => (
                  <tr key={ds.id} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/40">
                    <td className="px-4 py-3">
                      <p className="font-semibold text-[#101B35] dark:text-white">{ds.original_filename}</p>
                      <p className="text-xs text-slate-400">
                        {(ds.file_size_bytes / 1024).toFixed(1)} KB &bull; {new Date(ds.uploaded_at).toLocaleDateString()}
                      </p>
                    </td>
                    <td className="px-4 py-3 text-slate-600 dark:text-slate-300">
                      {ds.total_rows.toLocaleString()} &times; {ds.total_columns}
                    </td>
                    <td className="px-4 py-3">
                      <span className="rounded-lg bg-slate-100 dark:bg-slate-800 px-2 py-0.5 text-xs font-semibold uppercase">
                        {ds.file_format}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      {ds.quality_score != null ? (
                        <span
                          className={`rounded-full px-2.5 py-0.5 text-xs font-bold ${
                            ds.quality_score >= 75
                              ? "bg-green-100 text-[#16A34A]"
                              : ds.quality_score >= 55
                              ? "bg-amber-100 text-[#F59E0B]"
                              : "bg-red-100 text-[#DC2626]"
                          }`}
                        >
                          {ds.quality_score}/100
                        </span>
                      ) : (
                        <span className="text-xs text-slate-400">Not analyzed</span>
                      )}
                    </td>
                    <td className="px-4 py-3">
                      <span
                        className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                          ds.has_cleaned_version
                            ? "bg-cyan-100 text-cyan-800"
                            : "bg-slate-100 text-slate-500 dark:bg-slate-800"
                        }`}
                      >
                        {ds.has_cleaned_version ? "Cleaned" : "Original"}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex items-center justify-end gap-1.5">
                        <button
                          onClick={() => handlePreview(ds)}
                          title="Preview"
                          className="rounded-lg p-1.5 text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800"
                        >
                          <Eye className="h-4 w-4" />
                        </button>
                        <Link
                          to={`/analysis?dataset=${ds.id}`}
                          title="Analyze"
                          className="rounded-lg p-1.5 text-[#2563EB] hover:bg-blue-50 dark:hover:bg-blue-950/40"
                        >
                          <Activity className="h-4 w-4" />
                        </Link>
                        <Link
                          to={`/cleaning?dataset=${ds.id}`}
                          title="Clean"
                          className="rounded-lg p-1.5 text-[#16A34A] hover:bg-green-50 dark:hover:bg-green-950/40"
                        >
                          <Sparkles className="h-4 w-4" />
                        </Link>
                        <button
                          onClick={() => downloadWithAuth(`/api/datasets/${ds.id}/download`, ds.original_filename)}
                          title="Download Original"
                          className="rounded-lg p-1.5 text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800"
                        >
                          <Download className="h-4 w-4" />
                        </button>
                        <button
                          onClick={() => handleDelete(ds)}
                          title="Delete"
                          className="rounded-lg p-1.5 text-[#DC2626] hover:bg-red-50 dark:hover:bg-red-950/40"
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
      </div>

      {previewData && (
        <div className="card-surface p-5 space-y-3">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-base font-bold text-[#101B35] dark:text-white">Preview: {previewData.name}</h3>
              <p className="text-xs text-slate-500">
                Showing {previewData.rows?.length || 0} of {previewData.total_rows?.toLocaleString()} rows
              </p>
            </div>
            <button onClick={() => setPreviewData(null)} className="text-xs font-semibold text-slate-500 hover:text-slate-800">
              Close Preview
            </button>
          </div>
          <DataTable columns={previewData.columns} rows={previewData.rows} />
        </div>
      )}
    </div>
  );
}
