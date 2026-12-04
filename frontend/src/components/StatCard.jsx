import React from "react";

const TONE_CLASSES = {
  blue: "bg-blue-50 text-[#2563EB] dark:bg-blue-950/50 dark:text-blue-400",
  cyan: "bg-cyan-50 text-[#06B6D4] dark:bg-cyan-950/50 dark:text-cyan-400",
  green: "bg-green-50 text-[#16A34A] dark:bg-green-950/50 dark:text-green-400",
  amber: "bg-amber-50 text-[#F59E0B] dark:bg-amber-950/50 dark:text-amber-400",
  red: "bg-red-50 text-[#DC2626] dark:bg-red-950/50 dark:text-red-400",
  navy: "bg-slate-100 text-[#101B35] dark:bg-slate-800 dark:text-slate-200",
};

export default function StatCard({ title, value, subtitle, icon: Icon, tone = "blue" }) {
  return (
    <div className="card-surface p-5 transition-all hover:shadow-md">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
            {title}
          </p>
          <p className="mt-2 text-2xl font-bold text-[#101B35] dark:text-white">{value}</p>
          {subtitle && (
            <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">{subtitle}</p>
          )}
        </div>
        {Icon && (
          <div className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-xl ${TONE_CLASSES[tone] || TONE_CLASSES.blue}`}>
            <Icon className="h-5 w-5" />
          </div>
        )}
      </div>
    </div>
  );
}
