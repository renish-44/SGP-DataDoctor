import React from "react";

export default function ChartCard({ title, subtitle, actions, children, className = "" }) {
  return (
    <div className={`card-surface p-5 flex flex-col ${className}`}>
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-base font-bold text-[#101B35] dark:text-white">{title}</h3>
          {subtitle && (
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">{subtitle}</p>
          )}
        </div>
        {actions && <div className="flex items-center gap-2">{actions}</div>}
      </div>
      <div className="flex-1 min-h-[260px] w-full">{children}</div>
    </div>
  );
}
