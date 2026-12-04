import React, { useEffect, useState } from "react";
import toast from "react-hot-toast";
import { KeyRound, Save, Settings as SettingsIcon, ShieldCheck } from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import api from "../../services/api";

export default function AdminSettings() {
  const { refreshUser } = useAuth();
  const [profile, setProfile] = useState(null);
  const [name, setName] = useState("");
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [savingProfile, setSavingProfile] = useState(false);

  const [sysSettings, setSysSettings] = useState({
    max_upload_size_mb: 50,
    login_log_retention_days: 90,
    enable_demo_user: true,
    environment: "development",
    smtp_configured: false,
  });
  const [savingSys, setSavingSys] = useState(false);

  useEffect(() => {
    Promise.all([api.get("/api/admin/profile"), api.get("/api/admin/settings")])
      .then(([pRes, sRes]) => {
        setProfile(pRes.data);
        setName(pRes.data.name || "");
        setSysSettings(sRes.data);
      })
      .catch(() => toast.error("Failed to load administrator settings."));
  }, []);

  const saveProfile = async (e) => {
    e.preventDefault();
    if (newPassword && newPassword !== confirmPassword) {
      toast.error("New passwords do not match.");
      return;
    }
    setSavingProfile(true);
    try {
      const payload = { name };
      if (newPassword) {
        payload.current_password = currentPassword;
        payload.new_password = newPassword;
        payload.confirm_password = confirmPassword;
      }
      const res = await api.patch("/api/admin/profile", payload);
      setProfile((prev) => ({ ...prev, ...res.data.profile }));
      setCurrentPassword("");
      setNewPassword("");
      setConfirmPassword("");
      await refreshUser();
      toast.success("Administrator profile updated.");
    } catch (err) {
      toast.error(err?.response?.data?.detail || "Could not update profile.");
    } finally {
      setSavingProfile(false);
    }
  };

  const saveSystemSettings = async (e) => {
    e.preventDefault();
    setSavingSys(true);
    try {
      const res = await api.patch("/api/admin/settings", {
        max_upload_size_mb: Number(sysSettings.max_upload_size_mb),
        login_log_retention_days: Number(sysSettings.login_log_retention_days),
        enable_demo_user: Boolean(sysSettings.enable_demo_user),
      });
      setSysSettings(res.data.settings);
      toast.success("System settings saved.");
    } catch (err) {
      toast.error(err?.response?.data?.detail || "Failed to update system settings.");
    } finally {
      setSavingSys(false);
    }
  };

  return (
    <div className="max-w-3xl space-y-6">
      {/* Admin Profile */}
      <form onSubmit={saveProfile} className="card-surface p-6 space-y-4">
        <div className="flex items-center justify-between border-b border-slate-200 dark:border-slate-800 pb-3">
          <div className="flex items-center gap-2">
            <ShieldCheck className="h-5 w-5 text-[#2563EB]" />
            <h2 className="text-base font-bold text-[#101B35] dark:text-white">Administrator Profile &amp; Security</h2>
          </div>
          {profile?.must_change_password && (
            <span className="rounded-full bg-amber-100 px-2.5 py-0.5 text-xs font-bold text-amber-800">
              Default Password Active
            </span>
          )}
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label className="text-xs font-semibold uppercase text-slate-500">Admin Name</label>
            <input
              type="text"
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="mt-1 w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="text-xs font-semibold uppercase text-slate-500">Admin Email</label>
            <input
              type="email"
              disabled
              value={profile?.email || ""}
              className="mt-1 w-full rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-100 dark:bg-slate-800/50 px-3 py-2 text-sm text-slate-500"
            />
          </div>
        </div>

        <div className="pt-2 border-t border-slate-200 dark:border-slate-800 space-y-3">
          <div className="flex items-center gap-2 text-xs font-bold uppercase text-slate-500">
            <KeyRound className="h-4 w-4 text-[#06B6D4]" /> Change Administrator Password
          </div>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <input
              type="password"
              autoComplete="current-password"
              value={currentPassword}
              onChange={(e) => setCurrentPassword(e.target.value)}
              placeholder="Current password"
              className="rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
            />
            <input
              type="password"
              autoComplete="new-password"
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              placeholder="New password (min 6)"
              className="rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
            />
            <input
              type="password"
              autoComplete="new-password"
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              placeholder="Confirm new password"
              className="rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
            />
          </div>
        </div>

        <div className="flex justify-end">
          <button
            type="submit"
            disabled={savingProfile}
            className="inline-flex items-center gap-2 rounded-xl bg-[#2563EB] px-5 py-2.5 text-sm font-semibold text-white hover:bg-blue-700 disabled:opacity-60"
          >
            <Save className="h-4 w-4" /> {savingProfile ? "Saving..." : "Update Profile"}
          </button>
        </div>
      </form>

      {/* System Settings */}
      <form onSubmit={saveSystemSettings} className="card-surface p-6 space-y-4">
        <div className="flex items-center gap-2 border-b border-slate-200 dark:border-slate-800 pb-3">
          <SettingsIcon className="h-5 w-5 text-[#06B6D4]" />
          <h2 className="text-base font-bold text-[#101B35] dark:text-white">System Configuration</h2>
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label className="text-xs font-semibold uppercase text-slate-500">Max Dataset Upload Size (MB)</label>
            <input
              type="number"
              min={1}
              max={500}
              value={sysSettings.max_upload_size_mb}
              onChange={(e) => setSysSettings({ ...sysSettings, max_upload_size_mb: e.target.value })}
              className="mt-1 w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="text-xs font-semibold uppercase text-slate-500">Login Log Retention (Days)</label>
            <input
              type="number"
              min={7}
              max={365}
              value={sysSettings.login_log_retention_days}
              onChange={(e) => setSysSettings({ ...sysSettings, login_log_retention_days: e.target.value })}
              className="mt-1 w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
            />
          </div>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3 text-sm">
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              checked={Boolean(sysSettings.enable_demo_user)}
              onChange={(e) => setSysSettings({ ...sysSettings, enable_demo_user: e.target.checked })}
            />
            Enable development demo account (`example123@gmail.com`)
          </label>
          <span className="text-xs text-slate-500">
            Environment: <strong>{sysSettings.environment}</strong> &bull; SMTP:{" "}
            <strong>{sysSettings.smtp_configured ? "Configured" : "Not configured"}</strong>
          </span>
        </div>

        <div className="flex justify-end">
          <button
            type="submit"
            disabled={savingSys}
            className="inline-flex items-center gap-2 rounded-xl bg-[#101B35] px-5 py-2.5 text-sm font-semibold text-white hover:bg-slate-800 disabled:opacity-60"
          >
            <Save className="h-4 w-4" /> {savingSys ? "Saving..." : "Save System Settings"}
          </button>
        </div>
      </form>
    </div>
  );
}
