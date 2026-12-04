import React, { useEffect, useState } from "react";
import toast from "react-hot-toast";
import { Calendar, Clock, TrendingUp } from "lucide-react";
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import ChartCard from "../components/ChartCard";
import StatCard from "../components/StatCard";
import api from "../services/api";

export default function TimeSeries() {
  const [datasets, setDatasets] = useState([]);
  const [selectedId, setSelectedId] = useState("");
  const [columnsMeta, setColumnsMeta] = useState({ date_candidates: [], all_columns: [], numeric_columns: [] });
  const [dateCol, setDateCol] = useState("");
  const [valueCol, setValueCol] = useState("");
  const [profile, setProfile] = useState(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    api.get("/api/datasets/").then((res) => {
      setDatasets(res.data);
      if (res.data.length > 0) setSelectedId(res.data[0].id);
    });
  }, []);

  useEffect(() => {
    if (!selectedId) return;
    api.get(`/api/timeseries/${selectedId}/columns`).then((res) => {
      setColumnsMeta(res.data);
      setDateCol(res.data.date_candidates?.[0] || res.data.all_columns?.[0] || "");
      setValueCol(res.data.numeric_columns?.[0] || "");
      setProfile(null);
    });
  }, [selectedId]);

  const runProfile = async () => {
    if (!selectedId || !dateCol) return;
    setLoading(true);
    try {
      const res = await api.post("/api/timeseries/profile", {
        dataset_id: selectedId,
        date_col: dateCol,
        value_col: valueCol || null,
      });
      setProfile(res.data);
      toast.success("Time-series profile generated!");
    } catch (err) {
      toast.error(err?.response?.data?.detail || "Time-series profiling failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="card-surface p-5 grid grid-cols-1 gap-4 md:grid-cols-4 items-end">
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
          <label className="text-xs font-semibold uppercase text-slate-500">Date / Time Column</label>
          <select
            value={dateCol}
            onChange={(e) => setDateCol(e.target.value)}
            className="mt-1 w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
          >
            {columnsMeta.all_columns.map((c) => (
              <option key={c} value={c}>
                {c} {columnsMeta.date_candidates.includes(c) ? "(Detected Date)" : ""}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="text-xs font-semibold uppercase text-slate-500">Value Column (Optional)</label>
          <select
            value={valueCol}
            onChange={(e) => setValueCol(e.target.value)}
            className="mt-1 w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
          >
            <option value="">Record Count</option>
            {columnsMeta.numeric_columns.map((c) => (
              <option key={c} value={c}>{c}</option>
            ))}
          </select>
        </div>

        <button
          onClick={runProfile}
          disabled={!selectedId || !dateCol || loading}
          className="inline-flex items-center justify-center gap-2 rounded-xl bg-[#2563EB] px-4 py-2.5 text-sm font-semibold text-white hover:bg-blue-700 disabled:opacity-60"
        >
          <TrendingUp className="h-4 w-4" /> {loading ? "Profiling..." : "Profile Time-Series"}
        </button>
      </div>

      {profile && (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <StatCard title="Detected Frequency" value={profile.frequency_label?.toUpperCase()} subtitle={profile.inferred_interval} icon={Clock} tone="blue" />
            <StatCard title="Time Gaps" value={profile.gap_count} subtitle={`${profile.invalid_or_missing_dates} invalid date(s)`} icon={Calendar} tone={profile.gap_count > 0 ? "amber" : "green"} />
            <StatCard title="Trend Direction" value={(profile.trend || "N/A").toUpperCase()} subtitle={profile.value_column ? `Value: ${profile.value_column}` : "Count"} icon={TrendingUp} tone="cyan" />
            <StatCard title="Total Records" value={profile.total_valid_records} subtitle={profile.duration} tone="navy" />
          </div>

          <ChartCard title={`Time-Series Visualization (${profile.value_column || "Record Frequency"})`} subtitle={`${profile.start_date} → ${profile.end_date}`}>
            <ResponsiveContainer width="100%" height={320}>
              <LineChart data={profile.series || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="date" tick={{ fontSize: 10 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Line type="monotone" dataKey="value" stroke="#2563EB" strokeWidth={2.5} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </ChartCard>

          {profile.gaps?.length > 0 && (
            <div className="card-surface p-5">
              <h3 className="text-sm font-bold text-[#101B35] dark:text-white mb-3">Detected Time Gaps</h3>
              <div className="overflow-x-auto">
                <table className="min-w-full divide-y divide-slate-200 dark:divide-slate-800 text-sm">
                  <thead className="bg-slate-50 dark:bg-slate-800">
                    <tr>
                      <th className="px-4 py-2 text-left text-xs uppercase text-slate-500">From</th>
                      <th className="px-4 py-2 text-left text-xs uppercase text-slate-500">To</th>
                      <th className="px-4 py-2 text-left text-xs uppercase text-slate-500">Gap Duration</th>
                      <th className="px-4 py-2 text-left text-xs uppercase text-slate-500">Est. Missing Periods</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                    {profile.gaps.map((g, i) => (
                      <tr key={i}>
                        <td className="px-4 py-2">{g.from}</td>
                        <td className="px-4 py-2">{g.to}</td>
                        <td className="px-4 py-2">{g.gap_duration}</td>
                        <td className="px-4 py-2 font-semibold text-[#F59E0B]">{g.missing_periods_estimate}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
