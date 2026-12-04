import React, { useEffect, useState } from "react";
import toast from "react-hot-toast";
import { Download, FileCode, FileSpreadsheet, FileText, PlusCircle } from "lucide-react";
import api, { downloadWithAuth } from "../services/api";

const FORMAT_OPTIONS = [
  { id: "html", label: "Interactive Analysis Report (HTML)", icon: FileCode },
  { id: "pdf", label: "Executive Health Report (PDF)", icon: FileText },
  { id: "cleaned_csv", label: "Cleaned Dataset Export (CSV)", icon: FileSpreadsheet },
  { id: "cleaned_xlsx", label: "Cleaned Dataset Export (Excel)", icon: FileSpreadsheet },
];

export default function Reports() {
  const [datasets, setDatasets] = useState([]);
  const [selectedId, setSelectedId] = useState("");
  const [format, setFormat] = useState("html");
  const [includeAi, setIncludeAi] = useState(false);
  const [reports, setReports] = useState([]);
  const [generating, setGenerating] = useState(false);

  const loadReports = async () => {
    try {
      const res = await api.get("/api/reports/");
      setReports(res.data);
    } catch {
      toast.error("Failed to fetch reports.");
    }
  };

  useEffect(() => {
    api.get("/api/datasets/").then((res) => {
      setDatasets(res.data);
      if (res.data.length > 0) setSelectedId(res.data[0].id);
    });
    loadReports();
  }, []);

  const handleGenerate = async () => {
    if (!selectedId) return;
    setGenerating(true);
    try {
      const res = await api.post(`/api/reports/${selectedId}/generate`, {
        format,
        include_ai: includeAi,
      });
      toast.success(`Generated ${res.data.filename}`);
      await loadReports();
    } catch (err) {
      toast.error(err?.response?.data?.detail || "Report generation failed.");
    } finally {
      setGenerating(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="card-surface p-6 space-y-4">
        <h2 className="text-base font-bold text-[#101B35] dark:text-white">Generate Downloadable Report / Export</h2>
        <div className="grid grid-cols-1 gap-4 md:grid-cols-3 items-end">
          <div>
            <label className="text-xs font-semibold uppercase text-slate-500">Dataset</label>
            <select
              value={selectedId}
              onChange={(e) => setSelectedId(e.target.value)}
              className="mt-1 w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
            >
              {datasets.map((d) => (
                <option key={d.id} value={d.id}>{d.original_filename}</option>
              ))}
            </select>
          </div>

          <div>
            <label className="text-xs font-semibold uppercase text-slate-500">Export Format</label>
            <select
              value={format}
              onChange={(e) => setFormat(e.target.value)}
              className="mt-1 w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
            >
              {FORMAT_OPTIONS.map((opt) => (
                <option key={opt.id} value={opt.id}>{opt.label}</option>
              ))}
            </select>
          </div>

          <button
            onClick={handleGenerate}
            disabled={!selectedId || generating}
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-[#2563EB] px-4 py-2.5 text-sm font-semibold text-white hover:bg-blue-700 disabled:opacity-60"
          >
            <PlusCircle className="h-4 w-4" /> {generating ? "Generating..." : "Generate Report"}
          </button>
        </div>

        <label className="inline-flex items-center gap-2 text-sm text-slate-600 dark:text-slate-300">
          <input type="checkbox" checked={includeAi} onChange={(e) => setIncludeAi(e.target.checked)} />
          Include AI / rule-based executive recommendations in HTML/PDF report
        </label>
      </div>

      <div className="card-surface p-5">
        <h3 className="text-base font-bold text-[#101B35] dark:text-white mb-4">Generated Reports History</h3>
        {reports.length === 0 ? (
          <p className="py-8 text-center text-sm text-slate-400">No reports generated yet.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 dark:divide-slate-800 text-sm">
              <thead className="bg-slate-50 dark:bg-slate-800">
                <tr>
                  <th className="px-4 py-3 text-left text-xs uppercase text-slate-500">Report File</th>
                  <th className="px-4 py-3 text-left text-xs uppercase text-slate-500">Dataset</th>
                  <th className="px-4 py-3 text-left text-xs uppercase text-slate-500">Format</th>
                  <th className="px-4 py-3 text-left text-xs uppercase text-slate-500">Quality</th>
                  <th className="px-4 py-3 text-left text-xs uppercase text-slate-500">Created</th>
                  <th className="px-4 py-3 text-right text-xs uppercase text-slate-500">Download</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {reports.map((rep) => (
                  <tr key={rep.id}>
                    <td className="px-4 py-3 font-medium text-[#101B35] dark:text-white">{rep.filename}</td>
                    <td className="px-4 py-3">{rep.dataset_name}</td>
                    <td className="px-4 py-3 uppercase text-xs font-semibold">{rep.format}</td>
                    <td className="px-4 py-3">{rep.quality_score != null ? `${rep.quality_score}/100` : "-"}</td>
                    <td className="px-4 py-3 text-xs text-slate-500">{new Date(rep.created_at).toLocaleString()}</td>
                    <td className="px-4 py-3 text-right">
                      <button
                        onClick={() => downloadWithAuth(`/api/reports/${rep.id}/download`, rep.filename)}
                        className="inline-flex items-center gap-1.5 rounded-lg bg-[#101B35] px-3 py-1.5 text-xs font-semibold text-white hover:bg-slate-800"
                      >
                        <Download className="h-3.5 w-3.5" /> Download
                      </button>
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
