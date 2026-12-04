import React, { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import toast from "react-hot-toast";
import { CheckCircle2, Download, Eye, History, Play, Sparkles } from "lucide-react";
import DataTable from "../components/DataTable";
import api, { downloadWithAuth } from "../services/api";

const DEFAULT_OPTIONS = {
  drop_rows_with_nulls: false,
  drop_high_null_cols: false,
  drop_null_threshold: 0.6,
  numeric_impute: "median",
  categorical_impute: "mode",
  remove_duplicates: true,
  outlier_method: "none",
  outlier_action: "cap",
  iqr_multiplier: 1.5,
  z_threshold: 3.0,
  trim_whitespace: true,
  normalize_case: "none",
  encode_categoricals: "none",
  scale_numerics: "none",
  drop_constant_columns: true,
  drop_id_columns: false,
  drop_columns: [],
  rename_columns: {},
  cast_types: {},
};

export default function DataCleaning() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [datasets, setDatasets] = useState([]);
  const [selectedId, setSelectedId] = useState(searchParams.get("dataset") || "");
  const [options, setOptions] = useState(DEFAULT_OPTIONS);
  const [result, setResult] = useState(null);
  const [history, setHistory] = useState([]);
  const [running, setRunning] = useState(false);
  const [renameOld, setRenameOld] = useState("");
  const [renameNew, setRenameNew] = useState("");
  const [castCol, setCastCol] = useState("");
  const [castType, setCastType] = useState("float");

  const selectedDataset = datasets.find((d) => d.id === selectedId);
  const columns = selectedDataset?.columns || [];

  const loadDatasets = async () => {
    const res = await api.get("/api/datasets/");
    setDatasets(res.data);
    if (!selectedId && res.data.length > 0) setSelectedId(res.data[0].id);
  };

  const loadHistory = async (id) => {
    if (!id) return;
    try {
      const res = await api.get(`/api/cleaning/${id}/history`);
      setHistory(res.data);
    } catch {
      setHistory([]);
    }
  };

  useEffect(() => {
    loadDatasets();
  }, []);

  useEffect(() => {
    if (selectedId) {
      setSearchParams({ dataset: selectedId });
      setResult(null);
      loadHistory(selectedId);
    }
  }, [selectedId]);

  const runCleaning = async (previewOnly) => {
    if (!selectedId) return;
    setRunning(true);
    try {
      const res = await api.post(`/api/cleaning/${selectedId}`, {
        ...options,
        preview_only: previewOnly,
      });
      setResult(res.data);
      if (previewOnly) {
        toast.success("Preview ready — original dataset has not been modified.");
      } else {
        toast.success("Dataset cleaned & saved! Original file preserved.");
        await loadDatasets();
        await loadHistory(selectedId);
      }
    } catch (err) {
      toast.error(err?.response?.data?.detail || "Cleaning failed.");
    } finally {
      setRunning(false);
    }
  };

  const toggleDropCol = (col) => {
    setOptions((prev) => ({
      ...prev,
      drop_columns: prev.drop_columns.includes(col)
        ? prev.drop_columns.filter((c) => c !== col)
        : [...prev.drop_columns, col],
    }));
  };

  const addRename = () => {
    if (!renameOld || !renameNew.trim()) return;
    setOptions((prev) => ({
      ...prev,
      rename_columns: { ...prev.rename_columns, [renameOld]: renameNew.trim() },
    }));
    setRenameOld("");
    setRenameNew("");
  };

  const addCast = () => {
    if (!castCol) return;
    setOptions((prev) => ({
      ...prev,
      cast_types: { ...prev.cast_types, [castCol]: castType },
    }));
    setCastCol("");
  };

  return (
    <div className="space-y-6">
      {/* Dataset Bar */}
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

        <div className="flex flex-wrap gap-2">
          <button
            onClick={() => runCleaning(true)}
            disabled={!selectedId || running}
            className="inline-flex items-center gap-1.5 rounded-xl border border-[#2563EB] px-4 py-2 text-sm font-semibold text-[#2563EB] hover:bg-blue-50 dark:hover:bg-blue-950/30 disabled:opacity-50"
          >
            <Eye className="h-4 w-4" /> Preview Changes
          </button>
          <button
            onClick={() => runCleaning(false)}
            disabled={!selectedId || running}
            className="inline-flex items-center gap-1.5 rounded-xl bg-[#16A34A] px-4 py-2 text-sm font-semibold text-white hover:bg-green-700 disabled:opacity-50"
          >
            <Play className="h-4 w-4" /> {running ? "Processing..." : "Apply & Save Cleaned"}
          </button>
          {selectedDataset?.has_cleaned_version && (
            <button
              onClick={() =>
                downloadWithAuth(
                  `/api/cleaning/${selectedId}/download?format=csv`,
                  `cleaned_${selectedDataset.original_filename.replace(/\.[^.]+$/, "")}.csv`
                )
              }
              className="inline-flex items-center gap-1.5 rounded-xl bg-[#101B35] px-4 py-2 text-sm font-semibold text-white hover:bg-slate-800"
            >
              <Download className="h-4 w-4" /> Download Cleaned CSV
            </button>
          )}
        </div>
      </div>

      {/* Options Grid */}
      <div className="grid grid-cols-1 gap-5 md:grid-cols-2 xl:grid-cols-3">
        {/* Missing Values */}
        <div className="card-surface p-5 space-y-3">
          <h3 className="text-sm font-bold text-[#101B35] dark:text-white">Missing Value Handling</h3>
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={options.drop_rows_with_nulls}
              onChange={(e) => setOptions({ ...options, drop_rows_with_nulls: e.target.checked })}
            />
            Remove rows with missing values
          </label>
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={options.drop_high_null_cols}
              onChange={(e) => setOptions({ ...options, drop_high_null_cols: e.target.checked })}
            />
            Drop columns with &ge; {Math.round(options.drop_null_threshold * 100)}% missing
          </label>
          <div>
            <label className="text-xs font-semibold text-slate-500">Numeric Imputation</label>
            <select
              value={options.numeric_impute}
              onChange={(e) => setOptions({ ...options, numeric_impute: e.target.value })}
              className="mt-1 w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
            >
              <option value="median">Fill with Median</option>
              <option value="mean">Fill with Mean</option>
              <option value="knn">KNN Imputation (k=5)</option>
              <option value="none">Do Not Impute Numerics</option>
            </select>
          </div>
          <div>
            <label className="text-xs font-semibold text-slate-500">Categorical Imputation</label>
            <select
              value={options.categorical_impute}
              onChange={(e) => setOptions({ ...options, categorical_impute: e.target.value })}
              className="mt-1 w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
            >
              <option value="mode">Fill with Mode</option>
              <option value="none">Do Not Impute Categoricals</option>
            </select>
          </div>
        </div>

        {/* Duplicates & Outliers */}
        <div className="card-surface p-5 space-y-3">
          <h3 className="text-sm font-bold text-[#101B35] dark:text-white">Duplicates &amp; Outliers</h3>
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={options.remove_duplicates}
              onChange={(e) => setOptions({ ...options, remove_duplicates: e.target.checked })}
            />
            Remove exact duplicate rows
          </label>
          <div>
            <label className="text-xs font-semibold text-slate-500">Outlier Detection Method</label>
            <select
              value={options.outlier_method}
              onChange={(e) => setOptions({ ...options, outlier_method: e.target.value })}
              className="mt-1 w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
            >
              <option value="none">No Outlier Treatment</option>
              <option value="iqr">IQR Fences (1.5 × IQR)</option>
              <option value="zscore">Z-Score (&gt; 3.0 σ)</option>
            </select>
          </div>
          {options.outlier_method !== "none" && (
            <div>
              <label className="text-xs font-semibold text-slate-500">Outlier Action</label>
              <select
                value={options.outlier_action}
                onChange={(e) => setOptions({ ...options, outlier_action: e.target.value })}
                className="mt-1 w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
              >
                <option value="cap">Cap outliers to boundary fences</option>
                <option value="remove">Remove outlier rows</option>
              </select>
            </div>
          )}
        </div>

        {/* Categorical & Numeric Transforms */}
        <div className="card-surface p-5 space-y-3">
          <h3 className="text-sm font-bold text-[#101B35] dark:text-white">Encoding, Normalization &amp; Scaling</h3>
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={options.trim_whitespace}
              onChange={(e) => setOptions({ ...options, trim_whitespace: e.target.checked })}
            />
            Trim extra spaces in text columns
          </label>
          <div>
            <label className="text-xs font-semibold text-slate-500">Normalize Categorical Text</label>
            <select
              value={options.normalize_case}
              onChange={(e) => setOptions({ ...options, normalize_case: e.target.value })}
              className="mt-1 w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
            >
              <option value="none">Keep Original Casing</option>
              <option value="title">Title Case</option>
              <option value="lower">lowercase</option>
              <option value="upper">UPPERCASE</option>
            </select>
          </div>
          <div className="grid grid-cols-2 gap-2">
            <div>
              <label className="text-xs font-semibold text-slate-500">Encode Categoricals</label>
              <select
                value={options.encode_categoricals}
                onChange={(e) => setOptions({ ...options, encode_categoricals: e.target.value })}
                className="mt-1 w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-2 py-2 text-sm"
              >
                <option value="none">None</option>
                <option value="label">Label Encode</option>
                <option value="onehot">One-Hot Encode</option>
              </select>
            </div>
            <div>
              <label className="text-xs font-semibold text-slate-500">Scale Numerics</label>
              <select
                value={options.scale_numerics}
                onChange={(e) => setOptions({ ...options, scale_numerics: e.target.value })}
                className="mt-1 w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-2 py-2 text-sm"
              >
                <option value="none">None</option>
                <option value="standard">Standard (Z)</option>
                <option value="minmax">Min-Max [0,1]</option>
              </select>
            </div>
          </div>
        </div>
      </div>

      {/* Column Management */}
      <div className="card-surface p-5 space-y-4">
        <h3 className="text-sm font-bold text-[#101B35] dark:text-white">Column Management</h3>
        <div className="flex flex-wrap gap-4 text-sm">
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              checked={options.drop_constant_columns}
              onChange={(e) => setOptions({ ...options, drop_constant_columns: e.target.checked })}
            />
            Remove constant columns
          </label>
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              checked={options.drop_id_columns}
              onChange={(e) => setOptions({ ...options, drop_id_columns: e.target.checked })}
            />
            Remove unnecessary ID columns
          </label>
        </div>

        {columns.length > 0 && (
          <div>
            <p className="text-xs font-semibold text-slate-500 mb-2">Drop Specific Columns:</p>
            <div className="flex flex-wrap gap-1.5">
              {columns.map((col) => (
                <button
                  type="button"
                  key={col}
                  onClick={() => toggleDropCol(col)}
                  className={`rounded-lg px-2.5 py-1 text-xs font-medium border transition ${
                    options.drop_columns.includes(col)
                      ? "bg-red-100 text-[#DC2626] border-red-300"
                      : "bg-slate-50 dark:bg-slate-800 border-slate-200 dark:border-slate-700"
                  }`}
                >
                  {options.drop_columns.includes(col) ? `✕ ${col}` : col}
                </button>
              ))}
            </div>
          </div>
        )}

        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          <div className="flex gap-2 items-end">
            <div className="flex-1">
              <label className="text-xs font-semibold text-slate-500">Rename Column</label>
              <select
                value={renameOld}
                onChange={(e) => setRenameOld(e.target.value)}
                className="mt-1 w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
              >
                <option value="">Select column</option>
                {columns.map((c) => (
                  <option key={c} value={c}>{c}</option>
                ))}
              </select>
            </div>
            <input
              type="text"
              value={renameNew}
              onChange={(e) => setRenameNew(e.target.value)}
              placeholder="New name"
              className="flex-1 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
            />
            <button type="button" onClick={addRename} className="rounded-xl bg-slate-800 px-3 py-2 text-xs font-semibold text-white">
              Add
            </button>
          </div>

          <div className="flex gap-2 items-end">
            <div className="flex-1">
              <label className="text-xs font-semibold text-slate-500">Cast Data Type</label>
              <select
                value={castCol}
                onChange={(e) => setCastCol(e.target.value)}
                className="mt-1 w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
              >
                <option value="">Select column</option>
                {columns.map((c) => (
                  <option key={c} value={c}>{c}</option>
                ))}
              </select>
            </div>
            <select
              value={castType}
              onChange={(e) => setCastType(e.target.value)}
              className="rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
            >
              <option value="float">float</option>
              <option value="int">int</option>
              <option value="str">string</option>
              <option value="datetime">datetime</option>
              <option value="bool">bool</option>
            </select>
            <button type="button" onClick={addCast} className="rounded-xl bg-slate-800 px-3 py-2 text-xs font-semibold text-white">
              Add
            </button>
          </div>
        </div>
      </div>

      {/* Preview / Result */}
      {result && (
        <div className="card-surface p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2">
              {result.preview_only ? (
                <Sparkles className="h-5 w-5 text-[#2563EB]" />
              ) : (
                <CheckCircle2 className="h-5 w-5 text-[#16A34A]" />
              )}
              <h3 className="text-base font-bold text-[#101B35] dark:text-white">
                {result.preview_only ? "Cleaning Preview (Not Yet Saved)" : "Cleaned Dataset Applied"}
              </h3>
            </div>
            <span className="rounded-full bg-green-100 px-3 py-1 text-xs font-bold text-[#16A34A]">
              Post-Clean Quality Score: {result.post_cleaning_quality_score}/100 ({result.post_cleaning_health_status})
            </span>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-sm">
            <div className="rounded-xl bg-slate-50 dark:bg-slate-800 p-3">
              <p className="text-xs text-slate-500">Rows</p>
              <p className="font-bold">{result.before.rows} → {result.after.rows}</p>
            </div>
            <div className="rounded-xl bg-slate-50 dark:bg-slate-800 p-3">
              <p className="text-xs text-slate-500">Columns</p>
              <p className="font-bold">{result.before.columns} → {result.after.columns}</p>
            </div>
            <div className="rounded-xl bg-slate-50 dark:bg-slate-800 p-3">
              <p className="text-xs text-slate-500">Missing Cells</p>
              <p className="font-bold">{result.before.missing_values} → {result.after.missing_values}</p>
            </div>
            <div className="rounded-xl bg-slate-50 dark:bg-slate-800 p-3">
              <p className="text-xs text-slate-500">Duplicates</p>
              <p className="font-bold">{result.before.duplicate_rows} → {result.after.duplicate_rows}</p>
            </div>
          </div>

          <div>
            <h4 className="text-xs font-bold uppercase text-slate-500 mb-2">Cleaning Operations Log ({result.changes_count})</h4>
            {result.changes_log?.length ? (
              <ul className="space-y-1.5 text-sm">
                {result.changes_log.map((item, idx) => (
                  <li key={idx} className="rounded-lg bg-slate-50 dark:bg-slate-800/70 px-3 py-2">
                    <span className="font-mono text-xs font-bold text-[#2563EB] mr-2">[{item.operation}]</span>
                    <span>{item.details}</span>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-sm text-slate-400">No changes needed for the selected operations.</p>
            )}
          </div>

          <div>
            <h4 className="text-xs font-bold uppercase text-slate-500 mb-2">Cleaned Data Preview</h4>
            <DataTable columns={result.columns} rows={result.preview} />
          </div>
        </div>
      )}

      {/* Cleaning History */}
      {history.length > 0 && (
        <div className="card-surface p-5">
          <h3 className="text-sm font-bold text-[#101B35] dark:text-white mb-3 flex items-center gap-2">
            <History className="h-4 w-4 text-[#06B6D4]" /> Cleaning Job History
          </h3>
          <div className="space-y-2 text-sm">
            {history.map((job) => (
              <div key={job.id} className="flex flex-wrap items-center justify-between rounded-xl border border-slate-200 dark:border-slate-800 px-4 py-2.5">
                <div>
                  <p className="font-semibold">{job.changes_log?.length || 0} cleaning operation(s)</p>
                  <p className="text-xs text-slate-500">
                    {job.before?.rows} → {job.after?.rows} rows &bull; {new Date(job.created_at).toLocaleString()}
                  </p>
                </div>
                <span className="rounded-full bg-green-100 px-2.5 py-0.5 text-xs font-bold text-[#16A34A]">
                  {job.post_cleaning_quality_score}/100
                </span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
