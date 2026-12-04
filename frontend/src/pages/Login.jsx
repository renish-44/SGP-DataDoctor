import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import toast from "react-hot-toast";
import { ArrowRight, Check, Copy, Info, Lock, Mail } from "lucide-react";
import Logo from "../components/Logo";
import { useAuth } from "../context/AuthContext";

const DEMO_EMAIL = "example123@gmail.com";
const DEMO_PASSWORD = "example123";

export default function Login() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [copiedField, setCopiedField] = useState(null);

  const handleCopy = async (field, value) => {
    try {
      if (navigator.clipboard?.writeText) {
        await navigator.clipboard.writeText(value);
      } else {
        const el = document.createElement("textarea");
        el.value = value;
        el.setAttribute("readonly", "");
        el.style.position = "absolute";
        el.style.left = "-9999px";
        document.body.appendChild(el);
        el.select();
        document.execCommand("copy");
        document.body.removeChild(el);
      }
      setCopiedField(field);
      toast.success(field === "email" ? "Demo email copied!" : "Demo password copied!");
      setTimeout(() => {
        setCopiedField((current) => (current === field ? null : current));
      }, 1800);
    } catch {
      toast.error("Could not copy to clipboard.");
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      const loggedInUser = await login(email.trim(), password);
      toast.success("Welcome back to DataDoctor AI!");
      navigate(loggedInUser?.role === "admin" ? "/admin/dashboard" : "/dashboard");
    } catch (err) {
      toast.error(err?.response?.data?.detail || "Invalid email or password.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-[#101B35] via-[#15254A] to-[#0B1326] p-4">
      <div className="w-full max-w-md rounded-3xl bg-white dark:bg-slate-900 p-8 shadow-2xl border border-slate-200/70 dark:border-slate-800">
        <div className="mb-8 flex justify-center">
          <Logo />
        </div>
        <h2 className="text-2xl font-bold text-center text-[#101B35] dark:text-white">Sign in to your lab</h2>
        <p className="mt-1 text-center text-sm text-slate-500 dark:text-slate-400">
          Diagnose, clean, and visualize your datasets securely.
        </p>

        <form onSubmit={handleSubmit} autoComplete="off" className="mt-6 space-y-4">
          <div>
            <label
              htmlFor="login-email"
              className="block text-xs font-semibold uppercase tracking-wider text-slate-600 dark:text-slate-300 mb-1.5"
            >
              Email Address
            </label>
            <div className="relative">
              <Mail className="absolute left-3.5 top-3 h-4 w-4 text-slate-400" />
              <input
                id="login-email"
                name="datadoctor_login_email"
                type="email"
                required
                autoComplete="off"
                data-lpignore="true"
                data-form-type="other"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="example123@gmail.com"
                className="w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 pl-10 pr-4 py-2.5 text-sm focus:border-[#2563EB] focus:outline-none focus:ring-2 focus:ring-[#2563EB]/20"
              />
            </div>
          </div>

          <div>
            <div className="flex items-center justify-between mb-1.5">
              <label
                htmlFor="login-password"
                className="block text-xs font-semibold uppercase tracking-wider text-slate-600 dark:text-slate-300"
              >
                Password
              </label>
              <Link to="/forgot-password" className="text-xs font-semibold text-[#2563EB] hover:underline">
                Forgot password?
              </Link>
            </div>
            <div className="relative">
              <Lock className="absolute left-3.5 top-3 h-4 w-4 text-slate-400" />
              <input
                id="login-password"
                name="datadoctor_login_password"
                type="password"
                required
                autoComplete="new-password"
                data-lpignore="true"
                data-form-type="other"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Enter your password"
                className="w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 pl-10 pr-4 py-2.5 text-sm focus:border-[#2563EB] focus:outline-none focus:ring-2 focus:ring-[#2563EB]/20"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="w-full flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-[#2563EB] to-[#06B6D4] py-3 text-sm font-semibold text-white shadow-lg shadow-blue-500/25 hover:opacity-95 disabled:opacity-60 transition"
          >
            {submitting ? "Signing in..." : "Sign In"}
            <ArrowRight className="h-4 w-4" />
          </button>
        </form>

        {/* Demo Login Credentials */}
        <div className="mt-5 rounded-2xl border border-slate-200 dark:border-slate-700/80 bg-slate-50/90 dark:bg-slate-800/60 p-4">
          <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-[#101B35] dark:text-slate-100">
            <Info className="h-4 w-4 text-[#2563EB] shrink-0" />
            <span>Demo Login Credentials</span>
          </div>

          <div className="mt-3 space-y-2 text-xs">
            <div className="flex items-center justify-between gap-2 rounded-xl bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-700 px-3 py-2">
              <div className="min-w-0">
                <span className="text-slate-500 dark:text-slate-400 mr-1.5">Email:</span>
                <span className="font-mono font-semibold text-[#101B35] dark:text-white break-all">
                  {DEMO_EMAIL}
                </span>
              </div>
              <button
                type="button"
                onClick={() => handleCopy("email", DEMO_EMAIL)}
                aria-label="Copy demo email"
                className="inline-flex items-center gap-1 shrink-0 rounded-lg border border-slate-200 dark:border-slate-700 px-2.5 py-1 text-[11px] font-semibold text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800 transition"
              >
                {copiedField === "email" ? (
                  <>
                    <Check className="h-3.5 w-3.5 text-[#16A34A]" /> Copied
                  </>
                ) : (
                  <>
                    <Copy className="h-3.5 w-3.5" /> Copy
                  </>
                )}
              </button>
            </div>

            <div className="flex items-center justify-between gap-2 rounded-xl bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-700 px-3 py-2">
              <div className="min-w-0">
                <span className="text-slate-500 dark:text-slate-400 mr-1.5">Password:</span>
                <span className="font-mono font-semibold text-[#101B35] dark:text-white">
                  {DEMO_PASSWORD}
                </span>
              </div>
              <button
                type="button"
                onClick={() => handleCopy("password", DEMO_PASSWORD)}
                aria-label="Copy demo password"
                className="inline-flex items-center gap-1 shrink-0 rounded-lg border border-slate-200 dark:border-slate-700 px-2.5 py-1 text-[11px] font-semibold text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800 transition"
              >
                {copiedField === "password" ? (
                  <>
                    <Check className="h-3.5 w-3.5 text-[#16A34A]" /> Copied
                  </>
                ) : (
                  <>
                    <Copy className="h-3.5 w-3.5" /> Copy
                  </>
                )}
              </button>
            </div>
          </div>

          <p className="mt-2.5 text-[11px] text-slate-500 dark:text-slate-400">
            Use these demo credentials to explore DataDoctor AI.
          </p>
        </div>

        <p className="mt-6 text-center text-sm text-slate-500 dark:text-slate-400">
          Don&apos;t have an account?{" "}
          <Link to="/register" className="font-semibold text-[#2563EB] hover:underline">
            Create an account
          </Link>
        </p>
        <p className="mt-2 text-center text-xs text-slate-400">
          Administrator?{" "}
          <Link to="/admin/login" className="font-semibold text-[#06B6D4] hover:underline">
            Sign in to DataDoctor Administration
          </Link>
        </p>
      </div>
    </div>
  );
}
