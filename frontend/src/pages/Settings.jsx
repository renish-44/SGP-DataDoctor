import React, { useState } from "react";
import toast from "react-hot-toast";
import { Key, Save, Shield, User } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import api from "../services/api";

export default function Settings() {
  const { user, refreshUser, darkMode, toggleDarkMode } = useAuth();
  const [name, setName] = useState(user?.name || "");
  const [aiProvider, setAiProvider] = useState(user?.ai_provider || "ollama");
  const [aiModel, setAiModel] = useState(user?.ai_model || "");
  const [aiApiKey, setAiApiKey] = useState("");
  const [saving, setSaving] = useState(false);

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      const payload = { name, ai_provider: aiProvider, ai_model: aiModel };
      if (aiApiKey.trim()) payload.ai_api_key = aiApiKey.trim();
      await api.put("/api/auth/me", payload);
      await refreshUser();
      setAiApiKey("");
      toast.success("Profile and AI settings updated!");
    } catch (err) {
      toast.error(err?.response?.data?.detail || "Could not update settings.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="max-w-3xl space-y-6">
      <form onSubmit={handleSave} className="card-surface p-6 space-y-5">
        <div className="flex items-center gap-2 border-b border-slate-200 dark:border-slate-800 pb-3">
          <User className="h-5 w-5 text-[#2563EB]" />
          <h2 className="text-base font-bold text-[#101B35] dark:text-white">Account Profile &amp; AI Configuration</h2>
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label className="text-xs font-semibold uppercase text-slate-500">Full Name</label>
            <input
              type="text"
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="mt-1 w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="text-xs font-semibold uppercase text-slate-500">Email</label>
            <input
              type="email"
              disabled
              value={user?.email || ""}
              className="mt-1 w-full rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-100 dark:bg-slate-800/50 px-3 py-2 text-sm text-slate-500"
            />
          </div>
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label className="text-xs font-semibold uppercase text-slate-500">Default AI Provider</label>
            <select
              value={aiProvider}
              onChange={(e) => setAiProvider(e.target.value)}
              className="mt-1 w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
            >
              <option value="ollama">Ollama (Local, Private)</option>
              <option value="gemini">Google Gemini</option>
              <option value="openai">OpenAI</option>
              <option value="groq">Groq</option>
              <option value="claude">Anthropic Claude</option>
            </select>
          </div>
          <div>
            <label className="text-xs font-semibold uppercase text-slate-500">Custom Model Name (Optional)</label>
            <input
              type="text"
              value={aiModel}
              onChange={(e) => setAiModel(e.target.value)}
              placeholder="Leave blank for provider default"
              className="mt-1 w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
            />
          </div>
        </div>

        <div>
          <label className="text-xs font-semibold uppercase text-slate-500 flex items-center gap-1.5">
            <Key className="h-3.5 w-3.5" /> Provider API Key (Stored Server-Side Only)
          </label>
          <input
            type="password"
            value={aiApiKey}
            onChange={(e) => setAiApiKey(e.target.value)}
            placeholder={user?.has_api_key ? "API key is saved on server (enter to replace)" : "Enter API key for cloud AI provider (optional)"}
            className="mt-1 w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
          />
          <p className="mt-1 text-xs text-slate-500 flex items-center gap-1">
            <Shield className="h-3.5 w-3.5 text-[#16A34A]" />
            API keys are never sent back to the browser. Core EDA &amp; cleaning work without any API key.
          </p>
        </div>

        <div className="flex items-center justify-between pt-2">
          <label className="flex items-center gap-2 text-sm font-medium">
            <input type="checkbox" checked={darkMode} onChange={toggleDarkMode} />
            Enable Dark Mode
          </label>

          <button
            type="submit"
            disabled={saving}
            className="inline-flex items-center gap-2 rounded-xl bg-[#2563EB] px-5 py-2.5 text-sm font-semibold text-white hover:bg-blue-700 disabled:opacity-60"
          >
            <Save className="h-4 w-4" /> {saving ? "Saving..." : "Save Settings"}
          </button>
        </div>
      </form>
    </div>
  );
}
