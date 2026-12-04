import React, { useState } from "react";
import { useLocation } from "react-router-dom";
import Navbar from "../components/Navbar";
import Sidebar from "../components/Sidebar";

const PAGE_TITLES = {
  "/dashboard": "Analytics Dashboard",
  "/upload": "Upload Dataset",
  "/datasets": "My Datasets",
  "/analysis": "Automated Data Analysis (EDA)",
  "/quality": "Data Quality Inspection",
  "/cleaning": "Automatic Data Cleaning",
  "/visualizations": "Interactive Visualizations",
  "/ai-assistant": "AI DataDoctor Assistant",
  "/drift": "Train / Test Drift Detection",
  "/time-series": "Time-Series Profiling",
  "/ml-diagnostics": "ML Model Diagnostics",
  "/reports": "Reports & Exports",
  "/history": "Activity History",
  "/settings": "Profile & Settings",
};

export default function DashboardLayout({ children }) {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const { pathname } = useLocation();
  const title = PAGE_TITLES[pathname] || "DataDoctor AI";

  return (
    <div className="flex min-h-screen bg-[#F5F7FB] dark:bg-[#0B1326]">
      <Sidebar open={sidebarOpen} onClose={() => setSidebarOpen(false)} />
      <div className="flex flex-1 flex-col min-w-0">
        <Navbar title={title} onOpenSidebar={() => setSidebarOpen(true)} />
        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-[1440px] w-full mx-auto">
          {children}
        </main>
      </div>
    </div>
  );
}
