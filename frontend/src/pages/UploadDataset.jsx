import React, { useRef, useState } from "react";
import { Link } from "react-router-dom";
import toast from "react-hot-toast";
import { Activity, CheckCircle2, FileSpreadsheet, Sparkles, UploadCloud } from "lucide-react";
import DataTable from "../components/DataTable";
import api from "../services/api";

const ALLOWED_EXTS = [".csv", ".xlsx", ".xls", ".json"];
const MAX_MB = 50;

export default function UploadDataset() {
  const inputRef = useRef(null);
  const [dragging, setDragging] = useState(false);
  const [selectedFile, setSelectedFile] = useState(null);
  const [progress, setProgress] = useState(0);
  const [uploading, setUploading] = useState(false);
  const [uploadedResult, setUploadedResult] = useState(null);

  const validateAndSelect = (file) => {
    if (!file) return;
    const lower = file.name.toLowerCase();
    if (!ALLOWED_EXTS.some((ext) => lower.endsWith(ext))) {
      toast.error("Unsupported file format. Please upload CSV, XLSX, XLS, or JSON.");
      return;
    }
    if (file.size === 0) {
      toast.error("Selected file is empty.");
      return;
    }
    if (file.size > MAX_MB * 1024 * 1024) {
      toast.error(`File exceeds ${MAX_MB} MB limit.`);
      return;
    }
    setSelectedFile(file);
    setUploadedResult(null);
    setProgress(0);
  };

  const handleUpload = async () => {
    if (!selectedFile) return;
    const formData = new FormData();
    formData.append("file", selectedFile);

    setUploading(true);
    setProgress(0);
    try {
      const res = await api.post("/api/datasets/upload", formData, {
        headers: { "Content-Type": "multipart/form-data" },
        onUploadProgress: (evt) => {
          if (evt.total) {
            setProgress(Math.round((evt.loaded * 100) / evt.total));
          }
        },
      });
      setUploadedResult(res.data);
      toast.success("Dataset uploaded and validated successfully!");
    } catch (err) {
      toast.error(err?.response?.data?.detail || "Upload failed.");
    } finally {
      setUploading(false);
    }
  };

  const ds = uploadedResult?.dataset;

  return (
    <div className="space-y-6">
      <div className="card-surface p-6">
        <h2 className="text-lg font-bold text-[#101B35] dark:text-white">Upload Dataset</h2>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
          Supported formats: <strong>CSV</strong>, <strong>Excel (.xlsx, .xls)</strong>, and <strong>JSON</strong> (max {MAX_MB} MB).
        </p>

        <div
          onDragOver={(e) => {
            e.preventDefault();
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDragging(false);
            validateAndSelect(e.dataTransfer.files?.[0]);
          }}
          onClick={() => inputRef.current?.click()}
          className={`mt-5 cursor-pointer rounded-2xl border-2 border-dashed p-10 text-center transition-all ${
            dragging
              ? "border-[#2563EB] bg-blue-50/70 dark:bg-blue-950/30"
              : "border-slate-300 dark:border-slate-700 hover:border-[#2563EB]"
          }`}
        >
          <input
            ref={inputRef}
            type="file"
            accept=".csv,.xlsx,.xls,.json"
            className="hidden"
            onChange={(e) => validateAndSelect(e.target.files?.[0])}
          />
          <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-blue-50 dark:bg-blue-950/50 text-[#2563EB]">
            <UploadCloud className="h-7 w-7" />
          </div>
          <p className="mt-4 text-base font-semibold text-[#101B35] dark:text-white">
            Drag and drop your dataset here, or click to browse
          </p>
          <p className="mt-1 text-xs text-slate-500">Your data is securely stored and isolated to your account.</p>
        </div>

        {selectedFile && (
          <div className="mt-5 flex flex-col gap-4 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-800/50 p-4 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex items-center gap-3">
              <FileSpreadsheet className="h-8 w-8 text-[#2563EB]" />
              <div>
                <p className="text-sm font-semibold text-[#101B35] dark:text-white">{selectedFile.name}</p>
                <p className="text-xs text-slate-500">{(selectedFile.size / 1024).toFixed(1)} KB</p>
              </div>
            </div>
            <button
              onClick={handleUpload}
              disabled={uploading}
              className="rounded-xl bg-[#2563EB] px-5 py-2.5 text-sm font-semibold text-white hover:bg-blue-700 disabled:opacity-60"
            >
              {uploading ? `Uploading ${progress}%...` : "Upload & Inspect"}
            </button>
          </div>
        )}

        {uploading && (
          <div className="mt-4">
            <div className="h-2 w-full overflow-hidden rounded-full bg-slate-200 dark:bg-slate-800">
              <div
                className="h-full bg-gradient-to-r from-[#2563EB] to-[#06B6D4] transition-all"
                style={{ width: `${progress}%` }}
              />
            </div>
          </div>
        )}
      </div>

      {ds && (
        <div className="card-surface p-6 space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <CheckCircle2 className="h-6 w-6 text-[#16A34A]" />
              <div>
                <h3 className="text-lg font-bold text-[#101B35] dark:text-white">{ds.original_filename}</h3>
                <p className="text-xs text-slate-500">
                  {ds.total_rows.toLocaleString()} rows &bull; {ds.total_columns} columns &bull; {ds.file_format.toUpperCase()} &bull; {(ds.file_size_bytes / 1024).toFixed(1)} KB
                </p>
              </div>
            </div>
            <div className="flex flex-wrap gap-2">
              <Link
                to={`/analysis?dataset=${ds.id}`}
                className="inline-flex items-center gap-1.5 rounded-xl bg-[#2563EB] px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700"
              >
                <Activity className="h-4 w-4" /> Run Automated EDA
              </Link>
              <Link
                to={`/cleaning?dataset=${ds.id}`}
                className="inline-flex items-center gap-1.5 rounded-xl bg-[#16A34A] px-4 py-2 text-xs font-semibold text-white hover:bg-green-700"
              >
                <Sparkles className="h-4 w-4" /> Open Cleaning Studio
              </Link>
            </div>
          </div>

          <div>
            <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-2">Detected Columns &amp; Types</h4>
            <div className="flex flex-wrap gap-2">
              {ds.columns.map((col) => (
                <span
                  key={col}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 px-2.5 py-1 text-xs"
                >
                  <strong className="text-[#101B35] dark:text-white">{col}</strong>
                  <span className="text-slate-400">{ds.dtypes?.[col]}</span>
                </span>
              ))}
            </div>
          </div>

          <div>
            <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-2">Dataset Preview (First 25 Rows)</h4>
            <DataTable columns={ds.columns} rows={uploadedResult.preview || []} />
          </div>
        </div>
      )}
    </div>
  );
}
