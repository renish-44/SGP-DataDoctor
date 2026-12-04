import React from "react";

export default function Logo({ compact = false, lightText = false }) {
  return (
    <div className="flex items-center gap-3 select-none">
      {/* Custom SVG combining Database cylinder, Medical Cross, and Analytics Pulse */}
      <div className="relative flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-[#2563EB] to-[#06B6D4] shadow-md shadow-blue-500/25">
        <svg viewBox="0 0 40 40" className="h-7 w-7 text-white" fill="none">
          {/* Database rings */}
          <ellipse cx="20" cy="10" rx="11" ry="4" stroke="currentColor" strokeWidth="2" opacity="0.9" />
          <path d="M9 10v16c0 2.2 4.9 4 11 4s11-1.8 11-4V10" stroke="currentColor" strokeWidth="2" opacity="0.75" />
          {/* Medical cross */}
          <path d="M20 15v10M15 20h10" stroke="#FFFFFF" strokeWidth="2.6" strokeLinecap="round" />
          {/* Data pulse bar accent */}
          <circle cx="31" cy="30" r="3" fill="#16A34A" stroke="#101B35" strokeWidth="1.5" />
        </svg>
      </div>
      {!compact && (
        <div className="leading-tight">
          <div className={`text-lg font-extrabold tracking-tight ${lightText ? "text-white" : "text-[#101B35] dark:text-white"}`}>
            DataDoctor <span className="text-[#06B6D4]">AI</span>
          </div>
          <div className={`text-[11px] font-medium ${lightText ? "text-slate-300" : "text-slate-500 dark:text-slate-400"}`}>
            Your Intelligent Data Health Assistant
          </div>
        </div>
      )}
    </div>
  );
}
