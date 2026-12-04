import React, { useEffect, useState } from "react";
import toast from "react-hot-toast";
import { Cpu } from "lucide-react";
import { CartesianGrid, ResponsiveContainer, Scatter, ScatterChart, Tooltip, XAxis, YAxis } from "recharts";
import ChartCard from "../components/ChartCard";
import StatCard from "../components/StatCard";
import api from "../services/api";

export default function MLDiagnostics() {
  const [mode, setMode] = useState("classification");
  const [inputMode, setInputMode] = useState("manual");
  const [datasets, setDatasets] = useState([]);
  const [datasetId, setDatasetId] = useState("");
  const [actualCol, setActualCol] = useState("");
  const [predCol, setPredCol] = useState("");

  const [yTrueText, setYTrueText] = useState("1, 0, 1, 1, 0, 1, 0, 1");
  const [yPredText, setYPredText] = useState("1, 0, 1, 0, 0, 1, 1, 1");
  const [trainScore, setTrainScore] = useState("0.94");
  const [testScore, setTestScore] = useState("0.76");
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    api.get("/api/datasets/").then((res) => {
      setDatasets(res.data);
      if (res.data.length > 0) {
        setDatasetId(res.data[0].id);
        setActualCol(res.data[0].columns?.[0] || "");
        setPredCol(res.data[0].columns?.[1] || "");
      }
    });
  }, []);

  const currentDs = datasets.find((d) => d.id === datasetId);
  const cols = currentDs?.columns || [];

  const handleModeSwitch = (newMode) => {
    setMode(newMode);
    setResult(null);
    if (newMode === "regression") {
      setYTrueText("10.5, 20.1, 30.0, 41.2, 50.8");
      setYPredText("11.0, 19.4, 29.1, 40.5, 52.0");
    } else if (newMode === "classification") {
      setYTrueText("1, 0, 1, 1, 0, 1, 0, 1");
      setYPredText("1, 0, 1, 0, 0, 1, 1, 1");
    }
  };

  const parseArray = (txt, numeric = false) =>
    txt
      .split(",")
      .map((s) => s.trim())
      .filter((s) => s !== "")
      .map((s) => (numeric ? Number(s) : s));

  const runEvaluation = async () => {
    setLoading(true);
    try {
      if (mode === "fit") {
        const res = await api.post("/api/diagnostics/fit", {
          train_score: Number(trainScore),
          test_score: Number(testScore),
          metric_name: "Accuracy / R2",
        });
        setResult({ fit_diagnosis: res.data });
      } else if (mode === "classification") {
        const payload =
          inputMode === "dataset"
            ? {
                dataset_id: datasetId,
                actual_col: actualCol,
                pred_col: predCol,
                train_score: trainScore !== "" ? Number(trainScore) : null,
                test_score: testScore !== "" ? Number(testScore) : null,
              }
            : {
                y_true: parseArray(yTrueText, false),
                y_pred: parseArray(yPredText, false),
                train_score: trainScore !== "" ? Number(trainScore) : null,
                test_score: testScore !== "" ? Number(testScore) : null,
              };
        const res = await api.post("/api/diagnostics/classification", payload);
        setResult(res.data);
      } else {
        const payload =
          inputMode === "dataset"
            ? {
                dataset_id: datasetId,
                actual_col: actualCol,
                pred_col: predCol,
                train_score: trainScore !== "" ? Number(trainScore) : null,
                test_score: testScore !== "" ? Number(testScore) : null,
              }
            : {
                y_true: parseArray(yTrueText, true),
                y_pred: parseArray(yPredText, true),
                train_score: trainScore !== "" ? Number(trainScore) : null,
                test_score: testScore !== "" ? Number(testScore) : null,
              };
        const res = await api.post("/api/diagnostics/regression", payload);
        setResult(res.data);
      }
      toast.success("Model diagnostics computed!");
    } catch (err) {
      toast.error(err?.response?.data?.detail || "Diagnostics evaluation failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Mode Selector */}
      <div className="card-surface p-5 space-y-4">
        <div className="flex flex-wrap gap-2">
          {[
            ["classification", "Classification Metrics"],
            ["regression", "Regression Metrics"],
            ["fit", "Overfitting / Underfitting Check"],
          ].map(([id, label]) => (
            <button
              key={id}
              onClick={() => handleModeSwitch(id)}
              className={`rounded-xl px-4 py-2 text-sm font-semibold transition ${
                mode === id
                  ? "bg-[#2563EB] text-white"
                  : "bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300"
              }`}
            >
              {label}
            </button>
          ))}
        </div>

        {mode !== "fit" && (
          <div className="flex gap-3 text-xs font-semibold">
            <label className="flex items-center gap-1.5">
              <input type="radio" checked={inputMode === "manual"} onChange={() => setInputMode("manual")} />
              Paste Ground-Truth &amp; Predictions
            </label>
            <label className="flex items-center gap-1.5">
              <input type="radio" checked={inputMode === "dataset"} onChange={() => setInputMode("dataset")} />
              Evaluate from Uploaded Dataset Columns
            </label>
          </div>
        )}

        {mode !== "fit" && inputMode === "manual" && (
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            <div>
              <label className="text-xs font-semibold uppercase text-slate-500">y_true (comma-separated)</label>
              <textarea
                rows={2}
                value={yTrueText}
                onChange={(e) => setYTrueText(e.target.value)}
                className="mt-1 w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 p-2.5 text-sm font-mono"
              />
            </div>
            <div>
              <label className="text-xs font-semibold uppercase text-slate-500">y_pred (comma-separated)</label>
              <textarea
                rows={2}
                value={yPredText}
                onChange={(e) => setYPredText(e.target.value)}
                className="mt-1 w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 p-2.5 text-sm font-mono"
              />
            </div>
          </div>
        )}

        {mode !== "fit" && inputMode === "dataset" && (
          <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
            <div>
              <label className="text-xs font-semibold uppercase text-slate-500">Dataset</label>
              <select
                value={datasetId}
                onChange={(e) => setDatasetId(e.target.value)}
                className="mt-1 w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
              >
                {datasets.map((d) => (
                  <option key={d.id} value={d.id}>{d.original_filename}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="text-xs font-semibold uppercase text-slate-500">Actual Column (y_true)</label>
              <select
                value={actualCol}
                onChange={(e) => setActualCol(e.target.value)}
                className="mt-1 w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
              >
                {cols.map((c) => (
                  <option key={c} value={c}>{c}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="text-xs font-semibold uppercase text-slate-500">Predicted Column (y_pred)</label>
              <select
                value={predCol}
                onChange={(e) => setPredCol(e.target.value)}
                className="mt-1 w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
              >
                {cols.map((c) => (
                  <option key={c} value={c}>{c}</option>
                ))}
              </select>
            </div>
          </div>
        )}

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3 items-end">
          <div>
            <label className="text-xs font-semibold uppercase text-slate-500">Train Score (0–1, optional)</label>
            <input
              type="number"
              step="0.01"
              value={trainScore}
              onChange={(e) => setTrainScore(e.target.value)}
              className="mt-1 w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="text-xs font-semibold uppercase text-slate-500">Test Score (0–1, optional)</label>
            <input
              type="number"
              step="0.01"
              value={testScore}
              onChange={(e) => setTestScore(e.target.value)}
              className="mt-1 w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
            />
          </div>
          <button
            onClick={runEvaluation}
            disabled={loading}
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-[#2563EB] px-4 py-2.5 text-sm font-semibold text-white hover:bg-blue-700 disabled:opacity-60"
          >
            <Cpu className="h-4 w-4" /> {loading ? "Evaluating..." : "Run Diagnostics"}
          </button>
        </div>
      </div>

      {/* Classification Metrics */}
      {mode === "classification" && result?.metrics && (
        <>
          <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
            <StatCard title="Accuracy" value={`${(result.metrics.accuracy * 100).toFixed(2)}%`} tone="blue" />
            <StatCard title="Precision" value={`${(result.metrics.precision * 100).toFixed(2)}%`} tone="cyan" />
            <StatCard title="Recall" value={`${(result.metrics.recall * 100).toFixed(2)}%`} tone="green" />
            <StatCard title="F1 Score" value={`${(result.metrics.f1_score * 100).toFixed(2)}%`} tone="navy" />
          </div>

          <div className="card-surface p-5">
            <h3 className="text-base font-bold text-[#101B35] dark:text-white mb-3">Confusion Matrix</h3>
            <div className="overflow-x-auto">
              <table className="border-collapse text-sm">
                <thead>
                  <tr>
                    <th className="p-2 text-xs text-slate-500">Actual \ Pred</th>
                    {result.metrics.labels.map((lbl) => (
                      <th key={lbl} className="px-4 py-2 text-xs font-bold text-slate-600 dark:text-slate-300">
                        Pred: {lbl}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {result.metrics.confusion_matrix.map((row, rIdx) => (
                    <tr key={rIdx}>
                      <td className="px-4 py-2 text-xs font-bold text-slate-600 dark:text-slate-300">
                        Actual: {result.metrics.labels[rIdx]}
                      </td>
                      {row.map((val, cIdx) => (
                        <td
                          key={cIdx}
                          className={`border border-slate-200 dark:border-slate-700 px-6 py-3 text-center font-bold ${
                            rIdx === cIdx
                              ? "bg-blue-50 dark:bg-blue-950/50 text-[#2563EB]"
                              : "bg-white dark:bg-slate-900"
                          }`}
                        >
                          {val}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}

      {/* Regression Metrics */}
      {mode === "regression" && result?.metrics && (
        <>
          <div className="grid grid-cols-2 gap-4 sm:grid-cols-5">
            <StatCard title="MAE" value={result.metrics.mae} tone="blue" />
            <StatCard title="MSE" value={result.metrics.mse} tone="cyan" />
            <StatCard title="RMSE" value={result.metrics.rmse} tone="amber" />
            <StatCard title="R² Score" value={result.metrics.r2} tone={result.metrics.r2 >= 0.75 ? "green" : "red"} />
            <StatCard title="MAPE" value={result.metrics.mape != null ? `${result.metrics.mape}%` : "N/A"} tone="navy" />
          </div>

          {result.actual_vs_pred?.length > 0 && (
            <ChartCard title="Actual vs Predicted Scatter">
              <ResponsiveContainer width="100%" height={280}>
                <ScatterChart>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis type="number" dataKey="actual" name="Actual" />
                  <YAxis type="number" dataKey="predicted" name="Predicted" />
                  <Tooltip cursor={{ strokeDasharray: "3 3" }} />
                  <Scatter data={result.actual_vs_pred} fill="#2563EB" />
                </ScatterChart>
              </ResponsiveContainer>
            </ChartCard>
          )}
        </>
      )}

      {/* Fit Verdict */}
      {result?.fit_diagnosis && (
        <div className="card-surface p-5 space-y-2">
          <div className="flex items-center justify-between">
            <h3 className="text-base font-bold text-[#101B35] dark:text-white">Model Generalization Verdict</h3>
            <span
              className={`rounded-full px-3 py-1 text-xs font-bold uppercase ${
                result.fit_diagnosis.status === "optimal"
                  ? "bg-green-100 text-[#16A34A]"
                  : "bg-amber-100 text-[#B45309]"
              }`}
            >
              {result.fit_diagnosis.status} (Gap: {result.fit_diagnosis.gap})
            </span>
          </div>
          <p className="text-sm font-medium text-slate-700 dark:text-slate-200">{result.fit_diagnosis.verdict}</p>
          <ul className="list-disc pl-5 text-sm text-slate-600 dark:text-slate-300 space-y-1">
            {(result.fit_diagnosis.recommendations || []).map((r, i) => (
              <li key={i}>{r}</li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
