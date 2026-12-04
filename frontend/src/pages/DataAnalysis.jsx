import React, { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import toast from "react-hot-toast";
import { Activity, Copy, Database, HardDrive, Layers, Play } from "lucide-react";
import StatCard from "../components/StatCard";
import api from "../services/api";

export default function DataAnalysis() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [datasets, setDatasets] = useState([]);
  const [selectedId, setSelectedId] = useState(searchParams.get("dataset") || "");
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    api.get("/api/datasets/").then((res) => {
      setDatasets(res.data);
      if (!selectedId && res.data.length > 0) {
        setSelectedId(res.data[0].id);
      }
    });
  }, []);

  const loadAnalysis = async (id, forceRun = false) => {
    if (!id) return;
    setLoading(true);
    try {
      const res = forceRun
        ? await api.post(`/api/analysis/${id}`)
        : await api.get(`/api/analysis/${id}?auto_run=true`);
      setReport(res.data);
      if (forceRun) toast.success("Automated EDA completed!");
    } catch (err) {
      toast.error(err?.response?.data?.detail || "Failed to analyze dataset.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (selectedId) {
      setSearchParams({ dataset: selectedId });
      loadAnalysis(selectedId, false);
    }
  }, [selectedId]);

  const eda = report?.eda;
  const ov = eda?.overview;

  return (
    <div className="space-y-6">
      {/* Dataset Selector */}
      <div className="card-surface p-4 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex flex-1 items-center gap-3">
          <label className="text-sm font-semibold text-[#101B35] dark:text-white whitespace-nowrap">Dataset:</label>
          <select
            value={selectedId}
            onChange={(e) => setSelectedId(e.target.value)}
            className="w-full max-w-md rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
          >
            {datasets.map((ds) => (
              <option key={ds.id} value={ds.id}>
                {ds.original_filename} ({ds.total_rows} × {ds.total_columns})
              </option>
            ))}
          </select>
        </div>
        <button
          onClick={() => loadAnalysis(selectedId, true)}
          disabled={!selectedId || loading}
          className="inline-flex items-center gap-2 rounded-xl bg-[#2563EB] px-4 py-2 text-sm font-semibold text-white hover:bg-blue-700 disabled:opacity-60"
        >
          <Play className="h-4 w-4" /> {loading ? "Analyzing..." : "Re-run Full EDA"}
        </button>
      </div>

      {!datasets.length && !loading && (
        <div className="card-surface p-10 text-center text-sm text-slate-500">
          Upload a dataset first to perform Automated Exploratory Data Analysis.
        </div>
      )}

      {ov && (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-5">
            <StatCard title="Rows" value={ov.total_rows.toLocaleString()} icon={Database} tone="blue" />
            <StatCard
              title="Columns"
              value={ov.total_columns}
              subtitle={`${ov.numeric_columns_count} num / ${ov.categorical_columns_count} cat`}
              icon={Layers}
              tone="cyan"
            />
            <StatCard
              title="Missing Values"
              value={ov.total_missing_values.toLocaleString()}
              subtitle={`${ov.missing_percentage}% of all cells`}
              icon={Activity}
              tone={ov.missing_percentage > 5 ? "amber" : "green"}
            />
            <StatCard
              title="Duplicate Rows"
              value={ov.duplicate_rows.toLocaleString()}
              subtitle={`${ov.duplicate_percentage}% of rows`}
              icon={Copy}
              tone={ov.duplicate_rows > 0 ? "amber" : "green"}
            />
            <StatCard title="Memory Usage" value={`${ov.memory_usage_mb} MB`} icon={HardDrive} tone="navy" />
          </div>

          {/* Numeric Statistics */}
          <div className="card-surface p-5">
            <h3 className="text-base font-bold text-[#101B35] dark:text-white mb-3">
              Numeric Column Statistical Summary
            </h3>
            {eda.numeric_summary?.length ? (
              <div className="overflow-x-auto">
                <table className="min-w-full divide-y divide-slate-200 dark:divide-slate-800 text-xs sm:text-sm">
                  <thead className="bg-slate-50 dark:bg-slate-800">
                    <tr>
                      {["Column", "Mean", "Median", "Mode", "Std", "Var", "Min", "Q1", "Q3", "Max", "Skew", "Kurtosis", "Outliers"].map((h) => (
                        <th key={h} className="px-3 py-2.5 text-left font-semibold uppercase text-slate-500 whitespace-nowrap">{h}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                    {eda.numeric_summary.map((c) => (
                      <tr key={c.column}>
                        <td className="px-3 py-2 font-semibold text-[#101B35] dark:text-white">{c.column}</td>
                        <td className="px-3 py-2">{c.mean ?? "-"}</td>
                        <td className="px-3 py-2">{c.median ?? "-"}</td>
                        <td className="px-3 py-2">{c.mode ?? "-"}</td>
                        <td className="px-3 py-2">{c.std ?? "-"}</td>
                        <td className="px-3 py-2">{c.variance ?? "-"}</td>
                        <td className="px-3 py-2">{c.min ?? "-"}</td>
                        <td className="px-3 py-2">{c.q1 ?? "-"}</td>
                        <td className="px-3 py-2">{c.q3 ?? "-"}</td>
                        <td className="px-3 py-2">{c.max ?? "-"}</td>
                        <td className="px-3 py-2">{c.skewness ?? "-"}</td>
                        <td className="px-3 py-2">{c.kurtosis ?? "-"}</td>
                        <td className="px-3 py-2 font-semibold text-[#F59E0B]">{c.outliers_iqr_count}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p className="text-sm text-slate-400">No numeric columns present.</p>
            )}
          </div>

          {/* Categorical + Correlations */}
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <div className="card-surface p-5">
              <h3 className="text-base font-bold text-[#101B35] dark:text-white mb-3">Categorical Column Analysis</h3>
              {eda.categorical_summary?.length ? (
                <div className="space-y-3">
                  {eda.categorical_summary.map((c) => (
                    <div key={c.column} className="rounded-xl border border-slate-200 dark:border-slate-800 p-3">
                      <div className="flex items-center justify-between">
                        <span className="font-semibold text-sm text-[#101B35] dark:text-white">{c.column}</span>
                        <span className="text-xs text-slate-500">
                          {c.unique_count} unique &bull; Mode: <strong>{String(c.mode ?? "-")}</strong>
                        </span>
                      </div>
                      <div className="mt-2 flex flex-wrap gap-1.5">
                        {(c.top_values || []).slice(0, 5).map((tv) => (
                          <span key={tv.value} className="rounded-md bg-slate-100 dark:bg-slate-800 px-2 py-0.5 text-xs">
                            {tv.value}: {tv.count} ({tv.percentage}%)
                          </span>
                        ))}
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-sm text-slate-400">No categorical columns present.</p>
              )}
            </div>

            <div className="card-surface p-5">
              <h3 className="text-base font-bold text-[#101B35] dark:text-white mb-3">
                Strong Linear Correlations (|r| &ge; 0.6)
              </h3>
              {eda.correlations?.strong_pairs?.length ? (
                <div className="space-y-2">
                  {eda.correlations.strong_pairs.map((p, idx) => (
                    <div
                      key={idx}
                      className="flex items-center justify-between rounded-xl border border-slate-200 dark:border-slate-800 px-3.5 py-2.5 text-sm"
                    >
                      <span className="font-medium text-[#101B35] dark:text-white">{p.pair}</span>
                      <span
                        className={`rounded-full px-2.5 py-0.5 text-xs font-bold ${
                          p.direction === "positive" ? "bg-green-100 text-[#16A34A]" : "bg-red-100 text-[#DC2626]"
                        }`}
                      >
                        r = {p.correlation}
                      </span>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-sm text-slate-400">No strong linear correlations detected.</p>
              )}

              {ov.constant_columns?.length > 0 && (
                <div className="mt-4 rounded-xl bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-800 p-3 text-xs text-amber-800 dark:text-amber-200">
                  <strong>Constant Columns Detected:</strong> {ov.constant_columns.join(", ")}
                </div>
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
