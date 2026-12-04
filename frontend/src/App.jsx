import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { Toaster } from "react-hot-toast";
import AdminProtectedRoute from "./components/AdminProtectedRoute";
import ProtectedRoute from "./components/ProtectedRoute";
import { AuthProvider } from "./context/AuthContext";
import AdminLayout from "./layouts/AdminLayout";
import DashboardLayout from "./layouts/DashboardLayout";
import AIAssistant from "./pages/AIAssistant";
import ActivityHistory from "./pages/ActivityHistory";
import Dashboard from "./pages/Dashboard";
import DataAnalysis from "./pages/DataAnalysis";
import DataCleaning from "./pages/DataCleaning";
import DataQuality from "./pages/DataQuality";
import DriftDetection from "./pages/DriftDetection";
import ForgotPassword from "./pages/ForgotPassword";
import Login from "./pages/Login";
import MLDiagnostics from "./pages/MLDiagnostics";
import MyDatasets from "./pages/MyDatasets";
import Register from "./pages/Register";
import Reports from "./pages/Reports";
import Settings from "./pages/Settings";
import TimeSeries from "./pages/TimeSeries";
import UploadDataset from "./pages/UploadDataset";
import Visualizations from "./pages/Visualizations";
import ActivityMonitoring from "./pages/admin/ActivityMonitoring";
import AdminDashboard from "./pages/admin/AdminDashboard";
import AdminLogin from "./pages/admin/AdminLogin";
import AdminSettings from "./pages/admin/AdminSettings";
import DatasetMonitoring from "./pages/admin/DatasetMonitoring";
import LoginMonitoring from "./pages/admin/LoginMonitoring";
import SystemAnalytics from "./pages/admin/SystemAnalytics";
import UserManagement from "./pages/admin/UserManagement";

function ProtectedPage({ children }) {
  return (
    <ProtectedRoute>
      <DashboardLayout>{children}</DashboardLayout>
    </ProtectedRoute>
  );
}

function AdminPage({ children }) {
  return (
    <AdminProtectedRoute>
      <AdminLayout>{children}</AdminLayout>
    </AdminProtectedRoute>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Toaster position="top-right" />
        <Routes>
          {/* Public Auth Routes */}
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
          <Route path="/forgot-password" element={<ForgotPassword />} />
          <Route path="/admin/login" element={<AdminLogin />} />

          {/* Normal User Routes */}
          <Route path="/dashboard" element={<ProtectedPage><Dashboard /></ProtectedPage>} />
          <Route path="/upload" element={<ProtectedPage><UploadDataset /></ProtectedPage>} />
          <Route path="/datasets" element={<ProtectedPage><MyDatasets /></ProtectedPage>} />
          <Route path="/analysis" element={<ProtectedPage><DataAnalysis /></ProtectedPage>} />
          <Route path="/quality" element={<ProtectedPage><DataQuality /></ProtectedPage>} />
          <Route path="/cleaning" element={<ProtectedPage><DataCleaning /></ProtectedPage>} />
          <Route path="/visualizations" element={<ProtectedPage><Visualizations /></ProtectedPage>} />
          <Route path="/ai-assistant" element={<ProtectedPage><AIAssistant /></ProtectedPage>} />
          <Route path="/drift" element={<ProtectedPage><DriftDetection /></ProtectedPage>} />
          <Route path="/time-series" element={<ProtectedPage><TimeSeries /></ProtectedPage>} />
          <Route path="/ml-diagnostics" element={<ProtectedPage><MLDiagnostics /></ProtectedPage>} />
          <Route path="/reports" element={<ProtectedPage><Reports /></ProtectedPage>} />
          <Route path="/history" element={<ProtectedPage><ActivityHistory /></ProtectedPage>} />
          <Route path="/settings" element={<ProtectedPage><Settings /></ProtectedPage>} />

          {/* Admin Panel Routes */}
          <Route path="/admin/dashboard" element={<AdminPage><AdminDashboard /></AdminPage>} />
          <Route path="/admin/users" element={<AdminPage><UserManagement /></AdminPage>} />
          <Route path="/admin/login-activity" element={<AdminPage><LoginMonitoring /></AdminPage>} />
          <Route path="/admin/activities" element={<AdminPage><ActivityMonitoring /></AdminPage>} />
          <Route path="/admin/datasets" element={<AdminPage><DatasetMonitoring /></AdminPage>} />
          <Route path="/admin/analytics" element={<AdminPage><SystemAnalytics /></AdminPage>} />
          <Route path="/admin/settings" element={<AdminPage><AdminSettings /></AdminPage>} />

          <Route path="*" element={<Navigate to="/dashboard" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
