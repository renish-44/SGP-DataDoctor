import React, { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import toast from "react-hot-toast";
import { ArrowRight, Lock, Mail, ShieldCheck } from "lucide-react";
import Logo from "../../components/Logo";
import { useAuth } from "../../context/AuthContext";

export default function AdminLogin() {
  const { user, adminLogin } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (user?.role === "admin") {
      navigate("/admin/dashboard", { replace: true });
    }
  }, [user, navigate]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      await adminLogin(email.trim(), password);
      toast.success("Welcome to DataDoctor Administration.");
      navigate("/admin/dashboard");
    } catch (err) {
      toast.error(err?.response?.data?.detail || "Administrator authentication failed.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-[#0B1326] via-[#101B35] to-[#1E293B] p-4">
      <div className="w-full max-w-md rounded-3xl bg-white dark:bg-slate-900 p-8 shadow-2xl border border-slate-200/70 dark:border-slate-800">
        <div className="mb-6 flex flex-col items-center gap-3">
          <Logo />
          <span className="inline-flex items-center gap-1.5 rounded-full bg-[#101B35] px-3 py-1 text-xs font-bold uppercase tracking-wider text-[#06B6D4]">
            <ShieldCheck className="h-3.5 w-3.5" /> DataDoctor Administration
          </span>
        </div>

        <h2 className="text-2xl font-bold text-center text-[#101B35] dark:text-white">Administrator Portal</h2>
        <p className="mt-1 text-center text-sm text-slate-500 dark:text-slate-400">
          Authorized personnel only. All login attempts are monitored.
        </p>

        <form onSubmit={handleSubmit} autoComplete="off" className="mt-6 space-y-4">
          <div>
            <label
              htmlFor="admin-email"
              className="block text-xs font-semibold uppercase tracking-wider text-slate-600 dark:text-slate-300 mb-1.5"
            >
              Admin Email
            </label>
            <div className="relative">
              <Mail className="absolute left-3.5 top-3 h-4 w-4 text-slate-400" />
              <input
                id="admin-email"
                name="datadoctor_admin_email"
                type="email"
                required
                autoComplete="off"
                data-lpignore="true"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="Enter administrator email"
                className="w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 pl-10 pr-4 py-2.5 text-sm focus:border-[#2563EB] focus:outline-none focus:ring-2 focus:ring-[#2563EB]/20"
              />
            </div>
          </div>

          <div>
            <label
              htmlFor="admin-password"
              className="block text-xs font-semibold uppercase tracking-wider text-slate-600 dark:text-slate-300 mb-1.5"
            >
              Password
            </label>
            <div className="relative">
              <Lock className="absolute left-3.5 top-3 h-4 w-4 text-slate-400" />
              <input
                id="admin-password"
                name="datadoctor_admin_password"
                type="password"
                required
                autoComplete="new-password"
                data-lpignore="true"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Enter administrator password"
                className="w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 pl-10 pr-4 py-2.5 text-sm focus:border-[#2563EB] focus:outline-none focus:ring-2 focus:ring-[#2563EB]/20"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="w-full flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-[#101B35] via-[#2563EB] to-[#06B6D4] py-3 text-sm font-semibold text-white shadow-lg shadow-blue-500/20 hover:opacity-95 disabled:opacity-60 transition"
          >
            {submitting ? "Verifying..." : "Sign In to Admin Panel"}
            <ArrowRight className="h-4 w-4" />
          </button>
        </form>

        <p className="mt-6 text-center text-xs text-slate-500 dark:text-slate-400">
          Standard User?{" "}
          <Link to="/login" className="font-semibold text-[#2563EB] hover:underline">
            Go to User Login
          </Link>
        </p>
      </div>
    </div>
  );
}
