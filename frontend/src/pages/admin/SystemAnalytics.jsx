import React, { useEffect, useState } from "react";
import toast from "react-hot-toast";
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
import ChartCard from "../../components/ChartCard";
import api from "../../services/api";

const COLORS = ["#2563EB", "#06B6D4", "#16A34A", "#F59E0B", "#DC2626", "#7C3AED", "#0EA5E9"];

const RANGE_OPTIONS = [
  { id: "today", label: "Today" },
  { id: "7d", label: "Last 7 Days" },
  { id: "30d", label: "Last 30 Days" },
  { id: "90d", label: "Last 90 Days" },
  { id: "custom", label: "Custom" },
];

export default function SystemAnalytics() {
  const [range, setRange] = useState("30d");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [analytics, setAnalytics] = useState(null);
  const [loading, setLoading] = useState(true);

  const loadAnalytics = async () => {
    setLoading(true);
    try {
      const params = { range };
      if (range === "custom") {
        if (startDate) params.start_date = startDate;
        if (endDate) params.end_date = endDate;
      }
      const res = await api.get("/api/admin/analytics", { params });
      setAnalytics(res.data);
    } catch {
      toast.error("Failed to load system analytics.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (range !== "custom") loadAnalytics();
  }, [range]);

  return (
    <div className="space-y-6">
      {/* Date Range Filters */}
      <div className="card-surface p-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap gap-2">
          {RANGE_OPTIONS.map((opt) => (
            <button
              key={opt.id}
              onClick={() => setRange(opt.id)}
              className={`rounded-xl px-3.5 py-2 text-xs font-semibold transition ${
                range === opt.id
                  ? "bg-[#2563EB] text-white"
                  : "bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300"
              }`}
            >
              {opt.label}
            </button>
          ))}
        </div>

        {range === "custom" && (
          <div className="flex flex-wrap items-center gap-2">
            <input
              type="date"
              value={startDate}
              onChange={(e) => setStartDate(e.target.value)}
              className="rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-1.5 text-xs"
            />
            <span className="text-xs text-slate-400">to</span>
            <input
              type="date"
              value={endDate}
              onChange={(e) => setEndDate(e.target.value)}
              className="rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-1.5 text-xs"
            />
            <button
              onClick={loadAnalytics}
              className="rounded-xl bg-[#2563EB] px-3.5 py-1.5 text-xs font-semibold text-white"
            >
              Apply
            </button>
          </div>
        )}
      </div>

      {loading ? (
        <div className="card-surface p-10 text-center text-sm text-slate-400">Aggregating platform metrics...</div>
      ) : (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <ChartCard title="User Registration Trends">
            <ResponsiveContainer width="100%" height={260}>
              <AreaChart data={analytics?.user_registration_trends || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Area type="monotone" dataKey="registrations" stroke="#2563EB" fill="#2563EB" fillOpacity={0.2} />
              </AreaChart>
            </ResponsiveContainer>
          </ChartCard>

          <ChartCard title="Daily Login Activity">
            <ResponsiveContainer width="100%" height={260}>
              <LineChart data={analytics?.daily_login_activity || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Line type="monotone" dataKey="total" name="Total" stroke="#101B35" strokeWidth={2.5} />
                <Line type="monotone" dataKey="success" name="Successful" stroke="#16A34A" strokeWidth={2} />
                <Line type="monotone" dataKey="failed" name="Failed" stroke="#DC2626" strokeWidth={2} />
              </LineChart>
            </ResponsiveContainer>
          </ChartCard>

          <ChartCard title="Successful vs Failed Logins">
            <ResponsiveContainer width="100%" height={260}>
              <BarChart data={analytics?.login_outcome_breakdown || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="status" tick={{ fontSize: 11 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="count" radius={[8, 8, 0, 0]}>
                  {(analytics?.login_outcome_breakdown || []).map((entry, idx) => (
                    <Cell
                      key={idx}
                      fill={
                        entry.status === "Successful"
                          ? "#16A34A"
                          : entry.status === "Suspicious"
                          ? "#F59E0B"
                          : "#DC2626"
                      }
                    />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </ChartCard>

          <ChartCard title="Dataset Upload Trends">
            <ResponsiveContainer width="100%" height={260}>
              <BarChart data={analytics?.dataset_upload_trends || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="uploads" fill="#06B6D4" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </ChartCard>

          <ChartCard title="Analysis Activity">
            <ResponsiveContainer width="100%" height={260}>
              <AreaChart data={analytics?.analysis_activity || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Area type="monotone" dataKey="analyses" stroke="#2563EB" fill="#06B6D4" fillOpacity={0.25} />
              </AreaChart>
            </ResponsiveContainer>
          </ChartCard>

          <ChartCard title="Cleaning Activity">
            <ResponsiveContainer width="100%" height={260}>
              <BarChart data={analytics?.cleaning_activity || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="cleanings" fill="#16A34A" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </ChartCard>

          <ChartCard title="User Activity Distribution">
            <ResponsiveContainer width="100%" height={260}>
              <PieChart>
                <Pie
                  data={analytics?.user_activity_distribution || []}
                  dataKey="count"
                  nameKey="action"
                  outerRadius={90}
                  innerRadius={45}
                >
                  {(analytics?.user_activity_distribution || []).map((_, i) => (
                    <Cell key={i} fill={COLORS[i % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </ChartCard>

          <ChartCard title="Application Usage Trends">
            <ResponsiveContainer width="100%" height={260}>
              <LineChart data={analytics?.application_usage_trends || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Line type="monotone" dataKey="events" stroke="#7C3AED" strokeWidth={3} />
              </LineChart>
            </ResponsiveContainer>
          </ChartCard>
        </div>
      )}
    </div>
  );
}
