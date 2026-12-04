import React, { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import toast from "react-hot-toast";
import { AlertCircle, CheckCircle2, ShieldAlert, Sparkles } from "lucide-react";
import api from "../services/api";

const SEV_STYLE = {
  Critical: "bg-red-100 text-[#DC2626] border-red-200",
  High: "bg-orange-100 text-orange-700 border-orange-200",
  Medium: "bg-amber-100 text-[#B45309] border-amber-200",
  Low: "bg-green-100 text-[#16A34A] border-green-200",
};

export default function DataQuality() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [datasets, setDatasets] = useState([]);
  const [selectedId, setSelectedId] = useState(searchParams.get("dataset") || "");
  const [quality, setQuality] = useState(null);
  const [sevFilter, setSevFilter] = useState("ALL");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    api.get("/api/datasets/").then((res) => {
      setDatasets(res.data);
      if (!selectedId && res.data.length > 0) setSelectedId(res.data[0].id);
    });
  }, []);

  useEffect(() => {
    if (!selectedId) return;
    setSearchParams({ dataset: selectedId });
    setLoading(true);
    api
      .get(`/api/analysis/${selectedId}/quality`)
      .then((res) => setQuality(res.data.quality))
      .catch(() => toast.error("Failed to load quality inspection."))
      .finally(() => setLoading(false));
  }, [selectedId]);

  const filteredIssues = (quality?.issues || []).filter(
    (i) => sevFilter === "ALL" || i.severity === sevFilter
  );

  const scoreColor =
    (quality?.quality_score ?? 0) >= 85
      ? "text-[#16A34A]"
      : (quality?.quality_score ?? 0) >= 60
      ? "text-[#F59E0B]"
      : "text-[#DC2626]";

  return (
    <div className="space-y-6">
      <div className="card-surface p-4 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex flex-1 items-center gap-3">
          <label className="text-sm font-semibold text-[#101B35] dark:text-white">Dataset:</label>
          <select
            value={selectedId}
            onChange={(e) => setSelectedId(e.target.value)}
            className="w-full max-w-md rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
          >
            {datasets.map((ds) => (
              <option key={ds.id} value={ds.id}>
                {ds.original_filename}
              </option>
            ))}
          </select>
        </div>

        {selectedId && (
          <Link
            to={`/cleaning?dataset=${selectedId}`}
            className="inline-flex items-center gap-2 rounded-xl bg-[#16A34A] px-4 py-2 text-sm font-semibold text-white hover:bg-green-700"
          >
            <Sparkles className="h-4 w-4" /> Fix Issues in Cleaning Studio
          </Link>
        )}
      </div>

      {loading && <div className="card-surface p-8 text-center text-sm text-slate-500">Inspecting dataset health...</div>}

      {quality && !loading && (
        <>
          {/* Score & Breakdown */}
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
            <div className="card-surface p-6 flex flex-col items-center justify-center text-center">
              <p className="text-xs font-bold uppercase tracking-wider text-slate-500">Data Quality Score</p>
              <div className={`mt-3 text-5xl font-extrabold ${scoreColor}`}>{quality.quality_score}</div>
              <p className="text-xs text-slate-400 mt-1">out of 100</p>
              <span className="mt-3 rounded-full bg-slate-100 dark:bg-slate-800 px-3 py-1 text-xs font-bold">
                Health: {quality.health_status}
              </span>
            </div>

            <div className="card-surface p-6 lg:col-span-2">
              <h3 className="text-base font-bold text-[#101B35] dark:text-white mb-4">Score Penalty Breakdown</h3>
              <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 text-sm">
                {[
                  ["Missing Penalty", quality.score_breakdown?.missing_penalty],
                  ["Duplicate Penalty", quality.score_breakdown?.duplicate_penalty],
                  ["Outlier Penalty", quality.score_breakdown?.outlier_penalty],
                  ["Structural Penalty", quality.score_breakdown?.structural_penalty],
                  ["Consistency Penalty", quality.score_breakdown?.consistency_penalty],
                  ["Total Issues", quality.total_issues],
                ].map(([label, val]) => (
                  <div key={label} className="rounded-xl bg-slate-50 dark:bg-slate-800/70 p-3">
                    <p className="text-xs text-slate-500">{label}</p>
                    <p className="mt-1 text-lg font-bold text-[#101B35] dark:text-white">
                      {label === "Total Issues" ? val : `-${val ?? 0} pts`}
                    </p>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Recommendations */}
          <div className="card-surface p-5">
            <h3 className="text-base font-bold text-[#101B35] dark:text-white mb-3 flex items-center gap-2">
              <CheckCircle2 className="h-5 w-5 text-[#06B6D4]" /> Diagnostic Recommendations
            </h3>
            <ul className="space-y-2 text-sm text-slate-700 dark:text-slate-300">
              {(quality.recommendations || []).map((rec, i) => (
                <li key={i} className="flex items-start gap-2">
                  <span className="mt-1.5 h-1.5 w-1.5 rounded-full bg-[#2563EB] shrink-0" />
                  <span>{rec}</span>
                </li>
              ))}
            </ul>
          </div>

          {/* Issues Table */}
          <div className="card-surface p-5 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <h3 className="text-base font-bold text-[#101B35] dark:text-white flex items-center gap-2">
                <ShieldAlert className="h-5 w-5 text-[#F59E0B]" /> Detected Issues ({filteredIssues.length})
              </h3>
              <div className="flex flex-wrap gap-1.5">
                {["ALL", "Critical", "High", "Medium", "Low"].map((sev) => (
                  <button
                    key={sev}
                    onClick={() => setSevFilter(sev)}
                    className={`rounded-lg px-3 py-1 text-xs font-semibold transition ${
                      sevFilter === sev
                        ? "bg-[#101B35] text-white dark:bg-[#2563EB]"
                        : "bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300"
                    }`}
                  >
                    {sev} {sev !== "ALL" ? `(${quality.severity_counts?.[sev] || 0})` : ""}
                  </button>
                ))}
              </div>
            </div>

            {filteredIssues.length === 0 ? (
              <div className="rounded-xl border border-dashed border-slate-200 dark:border-slate-700 p-8 text-center text-sm text-slate-500">
                <AlertCircle className="mx-auto h-6 w-6 text-[#16A34A] mb-2" />
                No issues in this severity category!
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="min-w-full divide-y divide-slate-200 dark:divide-slate-800 text-sm">
                  <thead className="bg-slate-50 dark:bg-slate-800">
                    <tr>
                      <th className="px-4 py-3 text-left text-xs font-semibold uppercase text-slate-500">Severity</th>
                      <th className="px-4 py-3 text-left text-xs font-semibold uppercase text-slate-500">Issue</th>
                      <th className="px-4 py-3 text-left text-xs font-semibold uppercase text-slate-500">Column</th>
                      <th className="px-4 py-3 text-left text-xs font-semibold uppercase text-slate-500">Affected</th>
                      <th className="px-4 py-3 text-left text-xs font-semibold uppercase text-slate-500">Suggested Solution</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                    {filteredIssues.map((issue, idx) => (
                      <tr key={idx}>
                        <td className="px-4 py-3">
                          <span className={`inline-block rounded-full border px-2.5 py-0.5 text-xs font-bold ${SEV_STYLE[issue.severity] || ""}`}>
                            {issue.severity}
                          </span>
                        </td>
                        <td className="px-4 py-3 font-semibold text-[#101B35] dark:text-white">{issue.issue_name}</td>
                        <td className="px-4 py-3 font-mono text-xs">{issue.affected_column}</td>
                        <td className="px-4 py-3 whitespace-nowrap">
                          {issue.affected_records?.toLocaleString()} ({issue.affected_percentage}%)
                        </td>
                        <td className="px-4 py-3 text-slate-600 dark:text-slate-300">{issue.suggested_solution}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </>
      )}
    </div>
  );
}
