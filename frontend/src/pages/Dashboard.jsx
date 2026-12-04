import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import toast from "react-hot-toast";
import {
  Activity,
  AlertTriangle,
  Database,
  HeartPulse,
  Sparkles,
  UploadCloud,
} from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import ChartCard from "../components/ChartCard";
import StatCard from "../components/StatCard";
import api from "../services/api";

const PIE_COLORS = ["#2563EB", "#06B6D4", "#F59E0B", "#DC2626", "#16A34A", "#7C3AED"];

export default function Dashboard() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .get("/api/dashboard/stats")
      .then((res) => setData(res.data))
      .catch(() => toast.error("Failed to load dashboard statistics."))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-5">
        {[...Array(5)].map((_, i) => (
          <div key={i} className="card-surface h-28 animate-pulse bg-slate-200/60 dark:bg-slate-800/60" />
        ))}
      </div>
    );
  }

  const kpis = data?.kpis || {};
  const charts = data?.charts || {};

  return (
    <div className="space-y-6">
      {/* Header Banner */}
      <div className="rounded-2xl bg-gradient-to-r from-[#101B35] via-[#1B2F5E] to-[#1E3A8A] p-6 text-white shadow-lg">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <span className="inline-flex items-center gap-1.5 rounded-full bg-white/10 px-3 py-1 text-xs font-semibold text-[#06B6D4]">
              <HeartPulse className="h-3.5 w-3.5" /> DataDoctor Health Command
            </span>
            <h2 className="mt-2 text-2xl font-bold tracking-tight">Dataset Health Overview</h2>
            <p className="mt-1 text-sm text-slate-300">
              Monitor dataset uploads, quality scores, detected issues, and cleaning pipelines in real time.
            </p>
          </div>
          <Link
            to="/upload"
            className="inline-flex items-center gap-2 self-start rounded-xl bg-[#06B6D4] px-4 py-2.5 text-sm font-semibold text-[#101B35] shadow-md hover:bg-cyan-300 transition"
          >
            <UploadCloud className="h-4 w-4" /> Upload Dataset
          </Link>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-5">
        <StatCard title="Datasets Uploaded" value={kpis.total_datasets ?? 0} icon={Database} tone="blue" />
        <StatCard title="Datasets Analyzed" value={kpis.total_analyzed ?? 0} icon={Activity} tone="cyan" />
        <StatCard title="Datasets Cleaned" value={kpis.total_cleaned ?? 0} icon={Sparkles} tone="green" />
        <StatCard title="Detected Issues" value={kpis.total_detected_issues ?? 0} icon={AlertTriangle} tone="amber" />
        <StatCard
          title="Avg Quality Score"
          value={kpis.avg_quality_score ? `${kpis.avg_quality_score}/100` : "—"}
          subtitle="Across analyzed datasets"
          icon={HeartPulse}
          tone={kpis.avg_quality_score >= 75 ? "green" : kpis.avg_quality_score > 0 ? "amber" : "navy"}
        />
      </div>

      {/* Charts Row 1 */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <ChartCard title="Dataset Upload Activity" subtitle="Uploads per day">
          {charts.upload_activity?.length ? (
            <ResponsiveContainer width="100%" height={260}>
              <AreaChart data={charts.upload_activity}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Area type="monotone" dataKey="uploads" stroke="#2563EB" fill="#2563EB" fillOpacity={0.18} />
              </AreaChart>
            </ResponsiveContainer>
          ) : (
            <EmptyChart message="Upload datasets to track upload activity." />
          )}
        </ChartCard>

        <ChartCard title="Data Quality Trends" subtitle="Health score progression across analyses">
          {charts.quality_trends?.length ? (
            <ResponsiveContainer width="100%" height={260}>
              <LineChart data={charts.quality_trends}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="label" tick={{ fontSize: 11 }} />
                <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Line type="monotone" dataKey="quality_score" stroke="#06B6D4" strokeWidth={3} dot={{ r: 4 }} />
              </LineChart>
            </ResponsiveContainer>
          ) : (
            <EmptyChart message="Run analysis on a dataset to view quality score trends." />
          )}
        </ChartCard>
      </div>

      {/* Charts Row 2 */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <ChartCard title="Missing Values Distribution" subtitle="Missing percentage by dataset">
          {charts.missing_distribution?.length ? (
            <ResponsiveContainer width="100%" height={250}>
              <BarChart data={charts.missing_distribution}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="dataset" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="missing_pct" name="Missing %" fill="#F59E0B" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <EmptyChart message="No analyzed datasets yet." />
          )}
        </ChartCard>

        <ChartCard title="Issue Categories" subtitle="Breakdown of detected quality issues">
          {charts.issue_categories?.length ? (
            <ResponsiveContainer width="100%" height={250}>
              <PieChart>
                <Pie data={charts.issue_categories} dataKey="count" nameKey="category" outerRadius={85} innerRadius={45}>
                  {charts.issue_categories.map((_, i) => (
                    <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          ) : (
            <EmptyChart message="No quality issues recorded yet." />
          )}
        </ChartCard>

        <ChartCard title="Cleaning Activity" subtitle="Cleaning runs per day">
          {charts.cleaning_activity?.length ? (
            <ResponsiveContainer width="100%" height={250}>
              <BarChart data={charts.cleaning_activity}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="cleanings" fill="#16A34A" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <EmptyChart message="Run data cleaning to see cleaning activity." />
          )}
        </ChartCard>
      </div>

      {/* Recent Activity Panels */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <RecentListCard
          title="Recent Uploaded Datasets"
          items={data?.recent_uploads || []}
          empty="No datasets uploaded yet."
          renderItem={(item) => (
            <div key={item.id} className="flex items-center justify-between py-2.5">
              <div className="min-w-0">
                <p className="truncate text-sm font-semibold text-[#101B35] dark:text-white">{item.name}</p>
                <p className="text-xs text-slate-500">
                  {item.rows?.toLocaleString()} rows &times; {item.columns} cols &bull; {item.format?.toUpperCase()}
                </p>
              </div>
              <Link to={`/analysis?dataset=${item.id}`} className="text-xs font-semibold text-[#2563EB] hover:underline shrink-0 ml-2">
                Inspect
              </Link>
            </div>
          )}
        />

        <RecentListCard
          title="Recent Analyses"
          items={data?.recent_analyses || []}
          empty="No analyses run yet."
          renderItem={(item) => (
            <div key={item.id} className="flex items-center justify-between py-2.5">
              <div className="min-w-0">
                <p className="truncate text-sm font-semibold text-[#101B35] dark:text-white">{item.dataset_name}</p>
                <p className="text-xs text-slate-500">{item.issues_count} issue(s) &bull; {item.health_status}</p>
              </div>
              <span className="rounded-full bg-blue-50 dark:bg-blue-950/60 px-2.5 py-1 text-xs font-bold text-[#2563EB] shrink-0">
                {item.quality_score}/100
              </span>
            </div>
          )}
        />

        <RecentListCard
          title="Recent Cleaning Operations"
          items={data?.recent_cleanings || []}
          empty="No cleaning jobs run yet."
          renderItem={(item) => (
            <div key={item.id} className="flex items-center justify-between py-2.5">
              <div className="min-w-0">
                <p className="truncate text-sm font-semibold text-[#101B35] dark:text-white">{item.dataset_name}</p>
                <p className="text-xs text-slate-500">
                  {item.changes_count} step(s) &bull; {item.before_rows} → {item.after_rows} rows
                </p>
              </div>
              {item.post_cleaning_quality_score != null && (
                <span className="rounded-full bg-green-50 dark:bg-green-950/60 px-2.5 py-1 text-xs font-bold text-[#16A34A] shrink-0">
                  {item.post_cleaning_quality_score}/100
                </span>
              )}
            </div>
          )}
        />
      </div>
    </div>
  );
}

function EmptyChart({ message }) {
  return (
    <div className="flex h-[240px] items-center justify-center rounded-xl border border-dashed border-slate-200 dark:border-slate-700 text-sm text-slate-400">
      {message}
    </div>
  );
}

function RecentListCard({ title, items, empty, renderItem }) {
  return (
    <div className="card-surface p-5">
      <h3 className="text-sm font-bold text-[#101B35] dark:text-white mb-3">{title}</h3>
      {items.length ? (
        <div className="divide-y divide-slate-100 dark:divide-slate-800">{items.map(renderItem)}</div>
      ) : (
        <p className="text-sm text-slate-400 py-6 text-center">{empty}</p>
      )}
    </div>
  );
}
