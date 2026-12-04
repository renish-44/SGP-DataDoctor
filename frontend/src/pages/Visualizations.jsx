import React, { useEffect, useState } from "react";
import toast from "react-hot-toast";
import { BarChart3, Download, Sparkles } from "lucide-react";
import PlotlyChart, { exportPlotlyImage } from "../components/PlotlyChart";
import api from "../services/api";

const CHART_TYPES = [
  { id: "bar", label: "Bar Chart" },
  { id: "line", label: "Line Chart" },
  { id: "pie", label: "Pie Chart" },
  { id: "histogram", label: "Histogram" },
  { id: "scatter", label: "Scatter Plot" },
  { id: "box", label: "Box Plot" },
  { id: "violin", label: "Violin Plot" },
  { id: "heatmap", label: "Correlation Heatmap" },
  { id: "missing", label: "Missing Values Chart" },
  { id: "distribution", label: "Distribution Chart" },
];

export default function Visualizations() {
  const [datasets, setDatasets] = useState([]);
  const [selectedId, setSelectedId] = useState("");
  const [chartType, setChartType] = useState("histogram");
  const [xCol, setXCol] = useState("");
  const [yCol, setYCol] = useState("");
  const [groupBy, setGroupBy] = useState("");
  const [agg, setAgg] = useState("mean");
  const [source, setSource] = useState("original");
  const [figure, setFigure] = useState(null);
  const [plotEl, setPlotEl] = useState(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    api.get("/api/datasets/").then((res) => {
      setDatasets(res.data);
      if (res.data.length > 0) {
        setSelectedId(res.data[0].id);
        setXCol(res.data[0].columns?.[0] || "");
        setYCol(res.data[0].columns?.[1] || "");
      }
    });
  }, []);

  const currentDataset = datasets.find((d) => d.id === selectedId);
  const columns = currentDataset?.columns || [];

  const handleDatasetChange = (id) => {
    setSelectedId(id);
    const ds = datasets.find((d) => d.id === id);
    setXCol(ds?.columns?.[0] || "");
    setYCol(ds?.columns?.[1] || "");
    setGroupBy("");
    setFigure(null);
  };

  const generateChart = async () => {
    if (!selectedId) return;
    setLoading(true);
    try {
      const res = await api.post(`/api/visualization/${selectedId}`, {
        chart_type: chartType,
        x_col: xCol || null,
        y_col: yCol || null,
        group_by: groupBy || null,
        agg,
        source,
      });
      setFigure(res.data.figure);
    } catch (err) {
      toast.error(err?.response?.data?.detail || "Could not render chart.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="card-surface p-5 space-y-4">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <div>
            <label className="text-xs font-semibold uppercase text-slate-500">Dataset</label>
            <select
              value={selectedId}
              onChange={(e) => handleDatasetChange(e.target.value)}
              className="mt-1 w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
            >
              {datasets.map((d) => (
                <option key={d.id} value={d.id}>{d.original_filename}</option>
              ))}
            </select>
          </div>

          <div>
            <label className="text-xs font-semibold uppercase text-slate-500">Chart Type</label>
            <select
              value={chartType}
              onChange={(e) => setChartType(e.target.value)}
              className="mt-1 w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
            >
              {CHART_TYPES.map((ct) => (
                <option key={ct.id} value={ct.id}>{ct.label}</option>
              ))}
            </select>
          </div>

          <div>
            <label className="text-xs font-semibold uppercase text-slate-500">X-Axis / Primary Column</label>
            <select
              value={xCol}
              onChange={(e) => setXCol(e.target.value)}
              disabled={chartType === "heatmap" || chartType === "missing"}
              className="mt-1 w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm disabled:opacity-50"
            >
              <option value="">None</option>
              {columns.map((c) => (
                <option key={c} value={c}>{c}</option>
              ))}
            </select>
          </div>

          <div>
            <label className="text-xs font-semibold uppercase text-slate-500">Y-Axis / Value Column</label>
            <select
              value={yCol}
              onChange={(e) => setYCol(e.target.value)}
              disabled={["heatmap", "missing", "pie", "histogram", "distribution"].includes(chartType)}
              className="mt-1 w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm disabled:opacity-50"
            >
              <option value="">None</option>
              {columns.map((c) => (
                <option key={c} value={c}>{c}</option>
              ))}
            </select>
          </div>
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-4 items-end">
          <div>
            <label className="text-xs font-semibold uppercase text-slate-500">Categorical Grouping (Hue)</label>
            <select
              value={groupBy}
              onChange={(e) => setGroupBy(e.target.value)}
              className="mt-1 w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
            >
              <option value="">None</option>
              {columns.map((c) => (
                <option key={c} value={c}>{c}</option>
              ))}
            </select>
          </div>

          <div>
            <label className="text-xs font-semibold uppercase text-slate-500">Bar Aggregation</label>
            <select
              value={agg}
              onChange={(e) => setAgg(e.target.value)}
              disabled={chartType !== "bar"}
              className="mt-1 w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm disabled:opacity-50"
            >
              <option value="mean">Mean</option>
              <option value="sum">Sum</option>
              <option value="count">Count</option>
            </select>
          </div>

          <div>
            <label className="text-xs font-semibold uppercase text-slate-500">Data Version</label>
            <select
              value={source}
              onChange={(e) => setSource(e.target.value)}
              className="mt-1 w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
            >
              <option value="original">Original Dataset</option>
              {currentDataset?.has_cleaned_version && <option value="cleaned">Cleaned Dataset</option>}
            </select>
          </div>

          <div className="flex gap-2">
            <button
              onClick={generateChart}
              disabled={!selectedId || loading}
              className="flex-1 inline-flex items-center justify-center gap-2 rounded-xl bg-[#2563EB] px-4 py-2.5 text-sm font-semibold text-white hover:bg-blue-700 disabled:opacity-60"
            >
              <Sparkles className="h-4 w-4" /> {loading ? "Rendering..." : "Generate Chart"}
            </button>
            {figure && (
              <button
                onClick={() => exportPlotlyImage(plotEl, `datadoctor_${chartType}.png`)}
                className="inline-flex items-center gap-1.5 rounded-xl border border-slate-300 dark:border-slate-700 px-3 py-2.5 text-sm font-semibold hover:bg-slate-50 dark:hover:bg-slate-800"
                title="Export PNG"
              >
                <Download className="h-4 w-4" />
              </button>
            )}
          </div>
        </div>
      </div>

      <div className="card-surface p-5">
        {figure ? (
          <PlotlyChart figure={figure} height={470} onReady={setPlotEl} />
        ) : (
          <div className="flex h-[380px] flex-col items-center justify-center text-center text-slate-400">
            <BarChart3 className="h-10 w-10 mb-2 text-slate-300" />
            <p className="text-sm">Select chart options above and click <strong>Generate Chart</strong>.</p>
          </div>
        )}
      </div>
    </div>
  );
}
