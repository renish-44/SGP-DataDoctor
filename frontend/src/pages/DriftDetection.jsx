import React, { useEffect, useState } from "react";
import toast from "react-hot-toast";
import { AlertTriangle, GitCompare } from "lucide-react";
import StatCard from "../components/StatCard";
import api from "../services/api";

export default function DriftDetection() {
  const [datasets, setDatasets] = useState([]);
  const [trainId, setTrainId] = useState("");
  const [testId, setTestId] = useState("");
  const [threshold, setThreshold] = useState(0.1);
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    api.get("/api/datasets/").then((res) => {
      setDatasets(res.data);
      if (res.data.length >= 2) {
        setTrainId(res.data[0].id);
        setTestId(res.data[1].id);
      } else if (res.data.length === 1) {
        setTrainId(res.data[0].id);
      }
    });
  }, []);

  const compareDrift = async () => {
    if (!trainId || !testId) {
      toast.error("Please select both a training and a test dataset.");
      return;
    }
    setLoading(true);
    try {
      const res = await api.post("/api/drift/compare", {
        train_dataset_id: trainId,
        test_dataset_id: testId,
        threshold: Number(threshold),
      });
      setReport(res.data);
      toast.success("Drift comparison complete!");
    } catch (err) {
      toast.error(err?.response?.data?.detail || "Drift comparison failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="card-surface p-5 grid grid-cols-1 gap-4 md:grid-cols-4 items-end">
        <div>
          <label className="text-xs font-semibold uppercase text-slate-500">Reference / Training Dataset</label>
          <select
            value={trainId}
            onChange={(e) => setTrainId(e.target.value)}
            className="mt-1 w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
          >
            <option value="">Select train dataset</option>
            {datasets.map((d) => (
              <option key={d.id} value={d.id}>{d.original_filename}</option>
            ))}
          </select>
        </div>

        <div>
          <label className="text-xs font-semibold uppercase text-slate-500">Test / Production Dataset</label>
          <select
            value={testId}
            onChange={(e) => setTestId(e.target.value)}
            className="mt-1 w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
          >
            <option value="">Select test dataset</option>
            {datasets.map((d) => (
              <option key={d.id} value={d.id}>{d.original_filename}</option>
            ))}
          </select>
        </div>

        <div>
          <label className="text-xs font-semibold uppercase text-slate-500">JS Divergence Threshold ({threshold})</label>
          <input
            type="range"
            min="0.02"
            max="0.5"
            step="0.02"
            value={threshold}
            onChange={(e) => setThreshold(e.target.value)}
            className="mt-2 w-full"
          />
        </div>

        <button
          onClick={compareDrift}
          disabled={loading}
          className="inline-flex items-center justify-center gap-2 rounded-xl bg-[#2563EB] px-4 py-2.5 text-sm font-semibold text-white hover:bg-blue-700 disabled:opacity-60"
        >
          <GitCompare className="h-4 w-4" /> {loading ? "Comparing..." : "Compare Drift"}
        </button>
      </div>

      {report && (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-4">
            <StatCard title="Drift Score" value={`${report.drift_score}/100`} icon={AlertTriangle} tone={report.drift_score > 30 ? "red" : "amber"} />
            <StatCard title="Overall Severity" value={report.overall_severity} tone={report.overall_severity === "High" ? "red" : "cyan"} />
            <StatCard title="Shared Features" value={report.shared_columns_count} tone="blue" />
            <StatCard title="Drifted Features" value={report.affected_features_count} tone={report.affected_features_count > 0 ? "amber" : "green"} />
          </div>

          <div className="card-surface p-5 space-y-4">
            <h3 className="text-base font-bold text-[#101B35] dark:text-white">Feature Drift Diagnostics</h3>
            <div className="space-y-3">
              {report.all_features.map((f) => (
                <div key={f.column} className="rounded-xl border border-slate-200 dark:border-slate-800 p-4">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span className="font-bold text-[#101B35] dark:text-white">{f.column}</span>
                      <span className="rounded-md bg-slate-100 dark:bg-slate-800 px-2 py-0.5 text-xs uppercase">{f.type}</span>
                    </div>
                    <div className="flex items-center gap-2 text-xs">
                      <span>{f.drift_metric_name}: <strong>{f.drift_metric}</strong></span>
                      <span
                        className={`rounded-full px-2.5 py-0.5 font-bold ${
                          f.severity === "High"
                            ? "bg-red-100 text-[#DC2626]"
                            : f.severity === "Medium"
                            ? "bg-amber-100 text-[#B45309]"
                            : "bg-green-100 text-[#16A34A]"
                        }`}
                      >
                        {f.severity}
                      </span>
                    </div>
                  </div>
                  <div className="mt-2 grid grid-cols-1 sm:grid-cols-3 gap-2 text-xs text-slate-600 dark:text-slate-300">
                    <div>Missing %: Train {f.train_missing_pct}% vs Test {f.test_missing_pct}%</div>
                    {f.type === "numeric" ? (
                      <>
                        <div>Mean: {f.train_stats.mean} → {f.test_stats.mean}</div>
                        <div>Std: {f.train_stats.std} → {f.test_stats.std}</div>
                      </>
                    ) : (
                      <>
                        <div>Train Top: {f.train_stats.top_category}</div>
                        <div>Test Top: {f.test_stats.top_category}</div>
                      </>
                    )}
                  </div>
                  {f.possible_reasons?.length > 0 && (
                    <p className="mt-2 text-xs text-amber-700 dark:text-amber-300">
                      <strong>Reasons:</strong> {f.possible_reasons.join(" ")}
                    </p>
                  )}
                  {f.recommended_actions?.length > 0 && (
                    <p className="mt-1 text-xs text-[#2563EB]">
                      <strong>Recommended Actions:</strong> {f.recommended_actions.join(" ")}
                    </p>
                  )}
                </div>
              ))}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
