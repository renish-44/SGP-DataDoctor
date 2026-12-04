import React, { useEffect, useRef, useState } from "react";
import toast from "react-hot-toast";
import {
  AlertTriangle,
  Bot,
  CheckCircle2,
  RefreshCw,
  Send,
  ShieldCheck,
  Sparkles,
  Trash2,
  User,
  WifiOff,
} from "lucide-react";
import api from "../services/api";

const SUGGESTED_PROMPTS = [
  "Analyze my dataset.",
  "Find missing values.",
  "Explain data quality score.",
  "Recommend cleaning operations.",
  "Identify outliers.",
  "Explain important correlations.",
  "Prepare my dataset for machine learning.",
];

function renderInlineMarkdown(text) {
  const parts = text.split(/(`[^`]+`|\*\*[^*]+\*\*)/g);
  return parts.map((part, i) => {
    if (part.startsWith("`") && part.endsWith("`") && part.length >= 2) {
      return (
        <code
          key={i}
          className="rounded bg-slate-200/80 dark:bg-slate-700/80 px-1.5 py-0.5 font-mono text-xs text-[#101B35] dark:text-cyan-300"
        >
          {part.slice(1, -1)}
        </code>
      );
    }
    if (part.startsWith("**") && part.endsWith("**") && part.length >= 4) {
      return (
        <strong key={i} className="font-semibold text-[#101B35] dark:text-white">
          {part.slice(2, -2)}
        </strong>
      );
    }
    return <React.Fragment key={i}>{part}</React.Fragment>;
  });
}

function MarkdownContent({ content }) {
  if (!content) return null;
  const blocks = content.split(/(```[\s\S]*?```)/g);

  return (
    <div className="space-y-2 text-sm leading-relaxed">
      {blocks.map((block, bIdx) => {
        if (block.startsWith("```") && block.endsWith("```")) {
          const inner = block.slice(3, -3).replace(/^[a-zA-Z0-9_-]+\n/, "");
          return (
            <pre
              key={bIdx}
              className="overflow-x-auto rounded-xl bg-[#0B1326] p-3 font-mono text-xs text-slate-100"
            >
              <code>{inner}</code>
            </pre>
          );
        }

        const lines = block.split("\n");
        const elements = [];
        let listItems = [];
        let listOrdered = false;

        const flushList = (keyPrefix) => {
          if (!listItems.length) return;
          const Tag = listOrdered ? "ol" : "ul";
          elements.push(
            <Tag
              key={`${keyPrefix}-list`}
              className={`${listOrdered ? "list-decimal" : "list-disc"} pl-5 space-y-1`}
            >
              {listItems.map((item, idx) => (
                <li key={idx}>{renderInlineMarkdown(item)}</li>
              ))}
            </Tag>
          );
          listItems = [];
        };

        lines.forEach((rawLine, lIdx) => {
          const line = rawLine.trimEnd();
          if (!line.trim()) {
            flushList(`${bIdx}-${lIdx}`);
            return;
          }

          const headingMatch = line.match(/^(#{1,3})\s+(.*)$/);
          if (headingMatch) {
            flushList(`${bIdx}-${lIdx}`);
            const level = headingMatch[1].length;
            const cls =
              level === 1
                ? "text-base font-bold text-[#101B35] dark:text-white pt-1"
                : "text-sm font-bold text-[#101B35] dark:text-white pt-1";
            elements.push(
              <p key={`${bIdx}-${lIdx}`} className={cls}>
                {renderInlineMarkdown(headingMatch[2])}
              </p>
            );
            return;
          }

          const ulMatch = line.match(/^\s*[-*•]\s+(.*)$/);
          if (ulMatch) {
            if (listItems.length && listOrdered) flushList(`${bIdx}-${lIdx}`);
            listOrdered = false;
            listItems.push(ulMatch[1]);
            return;
          }

          const olMatch = line.match(/^\s*\d+[.)]\s+(.*)$/);
          if (olMatch) {
            if (listItems.length && !listOrdered) flushList(`${bIdx}-${lIdx}`);
            listOrdered = true;
            listItems.push(olMatch[1]);
            return;
          }

          flushList(`${bIdx}-${lIdx}`);
          elements.push(<p key={`${bIdx}-${lIdx}`}>{renderInlineMarkdown(line)}</p>);
        });

        flushList(`${bIdx}-end`);
        return <React.Fragment key={bIdx}>{elements}</React.Fragment>;
      })}
    </div>
  );
}

export default function AIAssistant() {
  const [datasets, setDatasets] = useState([]);
  const [selectedId, setSelectedId] = useState("");
  const [ollamaStatus, setOllamaStatus] = useState(null);
  const [checkingStatus, setCheckingStatus] = useState(true);
  const [selectedModel, setSelectedModel] = useState("");
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState([]);
  const [sending, setSending] = useState(false);
  const chatEndRef = useRef(null);

  const checkStatus = async (modelOverride) => {
    setCheckingStatus(true);
    try {
      const params = modelOverride ? { model: modelOverride } : {};
      const res = await api.get("/api/ai/status", { params });
      setOllamaStatus(res.data);
      if (!selectedModel && res.data.model) {
        setSelectedModel(res.data.model);
      }
    } catch {
      setOllamaStatus({
        status: "DISCONNECTED",
        connected: false,
        model_available: false,
        model: selectedModel || "llama3.2",
        available_models: [],
        message: "Ollama is not connected. Please start Ollama on your computer.",
      });
    } finally {
      setCheckingStatus(false);
    }
  };

  useEffect(() => {
    api
      .get("/api/datasets/")
      .then((res) => {
        setDatasets(res.data);
        if (res.data.length > 0) setSelectedId(res.data[0].id);
      })
      .catch(() => {});
    checkStatus();
  }, []);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, sending]);

  const sendMessage = async (promptText) => {
    const q = (promptText ?? question).trim();
    if (!q || sending) return;

    const historyPayload = messages
      .filter((m) => m.role === "user" || m.role === "assistant")
      .slice(-12)
      .map((m) => ({ role: m.role, content: m.content }));

    setMessages((prev) => [...prev, { role: "user", content: q }]);
    if (!promptText) setQuestion("");
    setSending(true);

    try {
      let res;
      if (selectedId) {
        res = await api.post("/api/ai/dataset-chat", {
          dataset_id: selectedId,
          message: q,
          history: historyPayload,
          model: selectedModel || null,
        });
      } else {
        res = await api.post("/api/ai/chat", {
          message: q,
          history: historyPayload,
          model: selectedModel || null,
        });
      }

      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: res.data.answer,
          model: res.data.model,
          provider: res.data.provider,
          datasetName: res.data.dataset_name,
        },
      ]);
    } catch (err) {
      const errMsg = err?.response?.data?.detail || "Failed to generate response from local Ollama.";
      toast.error(errMsg);
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: `**Connection / Model Notice:** ${errMsg}`,
          isError: true,
        },
      ]);
      checkStatus(selectedModel);
    } finally {
      setSending(false);
    }
  };

  const handleRecommendations = async () => {
    if (!selectedId || sending) {
      toast.error("Select a dataset first to generate recommendations.");
      return;
    }
    setMessages((prev) => [
      ...prev,
      { role: "user", content: "Generate complete data health & preprocessing recommendations." },
    ]);
    setSending(true);
    try {
      const res = await api.post("/api/ai/recommendations", {
        dataset_id: selectedId,
        model: selectedModel || null,
      });
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: res.data.answer,
          model: res.data.model,
          provider: res.data.provider,
          datasetName: res.data.dataset_name,
        },
      ]);
    } catch (err) {
      const errMsg = err?.response?.data?.detail || "Could not generate AI recommendations.";
      toast.error(errMsg);
      checkStatus(selectedModel);
    } finally {
      setSending(false);
    }
  };

  const statusValue = ollamaStatus?.status || "DISCONNECTED";
  const statusBadge =
    statusValue === "CONNECTED"
      ? {
          cls: "bg-green-100 text-[#16A34A] border-green-200 dark:bg-green-950/40 dark:border-green-800",
          Icon: CheckCircle2,
          label: `CONNECTED (${ollamaStatus?.resolved_model || ollamaStatus?.model || "llama3.2"})`,
        }
      : statusValue === "MODEL NOT FOUND"
      ? {
          cls: "bg-amber-100 text-amber-800 border-amber-200 dark:bg-amber-950/40 dark:border-amber-800",
          Icon: AlertTriangle,
          label: "MODEL NOT FOUND",
        }
      : {
          cls: "bg-red-100 text-[#DC2626] border-red-200 dark:bg-red-950/40 dark:border-red-800",
          Icon: WifiOff,
          label: "DISCONNECTED",
        };

  return (
    <div className="space-y-5">
      {/* Header & Ollama Connection Status */}
      <div className="card-surface p-5 space-y-4">
        <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
          <div>
            <h2 className="text-lg font-bold text-[#101B35] dark:text-white flex items-center gap-2">
              <Bot className="h-5 w-5 text-[#2563EB]" /> DataDoctor AI Assistant
            </h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Powered by local Ollama ({selectedModel || "llama3.2"}) — private, metadata-only dataset intelligence.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <span
              className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-bold ${statusBadge.cls}`}
            >
              <statusBadge.Icon className="h-3.5 w-3.5" />
              {checkingStatus ? "Checking Ollama..." : statusBadge.label}
            </span>

            <button
              type="button"
              onClick={() => checkStatus(selectedModel)}
              disabled={checkingStatus}
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 dark:border-slate-700 px-3 py-1.5 text-xs font-semibold text-slate-700 dark:text-slate-200 hover:bg-slate-50 dark:hover:bg-slate-800 disabled:opacity-50"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${checkingStatus ? "animate-spin" : ""}`} />
              Retry Connection
            </button>
          </div>
        </div>

        {!checkingStatus && statusValue !== "CONNECTED" && (
          <div
            className={`rounded-xl border p-3 text-xs font-medium flex flex-wrap items-center justify-between gap-2 ${
              statusValue === "MODEL NOT FOUND"
                ? "border-amber-300 bg-amber-50 text-amber-900 dark:bg-amber-950/30 dark:text-amber-200"
                : "border-red-300 bg-red-50 text-red-900 dark:bg-red-950/30 dark:text-red-200"
            }`}
          >
            <span>
              {statusValue === "MODEL NOT FOUND"
                ? `AI model not found. Please download ${ollamaStatus?.model || "llama3.2"} using ollama pull ${ollamaStatus?.model || "llama3.2"}.`
                : "Ollama is not connected. Please start Ollama on your computer."}
            </span>
          </div>
        )}

        {/* Dataset, Model & Privacy Row */}
        <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between pt-2 border-t border-slate-200/80 dark:border-slate-800">
          <div className="flex flex-wrap items-center gap-2.5">
            <select
              value={selectedId}
              onChange={(e) => setSelectedId(e.target.value)}
              className="rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
            >
              <option value="">General Data Science Chat (No Dataset)</option>
              {datasets.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.original_filename} ({d.total_rows} × {d.total_columns})
                </option>
              ))}
            </select>

            {ollamaStatus?.available_models?.length > 0 && (
              <select
                value={selectedModel}
                onChange={(e) => {
                  setSelectedModel(e.target.value);
                  checkStatus(e.target.value);
                }}
                className="rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
              >
                {ollamaStatus.available_models.map((m) => (
                  <option key={m} value={m}>
                    Model: {m}
                  </option>
                ))}
              </select>
            )}

            <button
              type="button"
              onClick={handleRecommendations}
              disabled={!selectedId || sending || statusValue !== "CONNECTED"}
              className="inline-flex items-center gap-1.5 rounded-xl bg-[#101B35] px-3.5 py-2 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-50"
            >
              <Sparkles className="h-3.5 w-3.5 text-[#06B6D4]" /> Get Recommendations
            </button>

            {messages.length > 0 && (
              <button
                type="button"
                onClick={() => setMessages([])}
                className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 dark:border-slate-700 px-3 py-2 text-xs font-semibold text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800"
              >
                <Trash2 className="h-3.5 w-3.5" /> Clear Conversation
              </button>
            )}
          </div>

          <div className="inline-flex items-center gap-2 rounded-xl bg-green-50 dark:bg-green-950/40 px-3 py-2 text-xs font-medium text-[#16A34A]">
            <ShieldCheck className="h-4 w-4 shrink-0" />
            100% Local Ollama &bull; Only metadata &amp; stats sent (zero raw rows).
          </div>
        </div>
      </div>

      {/* Suggested Prompts */}
      <div className="flex flex-wrap gap-2">
        {SUGGESTED_PROMPTS.map((q) => (
          <button
            key={q}
            onClick={() => sendMessage(q)}
            disabled={sending || statusValue !== "CONNECTED"}
            className="inline-flex items-center gap-1.5 rounded-full border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 px-3.5 py-1.5 text-xs font-medium text-slate-700 dark:text-slate-200 hover:border-[#2563EB] hover:text-[#2563EB] disabled:opacity-50 transition"
          >
            <Sparkles className="h-3 w-3 text-[#06B6D4]" /> {q}
          </button>
        ))}
      </div>

      {/* Chat Area */}
      <div className="card-surface flex flex-col h-[520px]">
        <div className="flex-1 overflow-y-auto p-5 space-y-4">
          {messages.length === 0 ? (
            <div className="h-full flex flex-col items-center justify-center text-center text-slate-400">
              <Bot className="h-12 w-12 text-[#2563EB] mb-3" />
              <p className="text-base font-semibold text-[#101B35] dark:text-white">
                Ask DataDoctor AI ({selectedModel || "llama3.2"})
              </p>
              <p className="mt-1 max-w-md text-xs">
                Select a dataset above and click a suggested prompt or ask any question about missing values, outliers,
                correlations, cleaning, or machine learning readiness.
              </p>
            </div>
          ) : (
            messages.map((msg, idx) => (
              <div key={idx} className={`flex gap-3 ${msg.role === "user" ? "justify-end" : "justify-start"}`}>
                {msg.role === "assistant" && (
                  <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-[#2563EB] text-white">
                    <Bot className="h-4 w-4" />
                  </div>
                )}
                <div
                  className={`max-w-[85%] sm:max-w-[78%] rounded-2xl px-4 py-3 ${
                    msg.role === "user"
                      ? "bg-[#101B35] text-white text-sm whitespace-pre-wrap"
                      : msg.isError
                      ? "bg-red-50 dark:bg-red-950/30 border border-red-200 dark:border-red-800 text-red-900 dark:text-red-200"
                      : "bg-slate-100 dark:bg-slate-800 text-slate-800 dark:text-slate-100"
                  }`}
                >
                  {msg.role === "user" ? msg.content : <MarkdownContent content={msg.content} />}
                  {msg.role === "assistant" && !msg.isError && (
                    <div className="mt-2 pt-2 border-t border-slate-200 dark:border-slate-700 text-[11px] text-slate-500">
                      Local Ollama &bull; Model: <strong>{msg.model || selectedModel || "llama3.2"}</strong>
                      {msg.datasetName ? ` • Dataset: ${msg.datasetName}` : ""}
                    </div>
                  )}
                </div>
                {msg.role === "user" && (
                  <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-[#06B6D4] text-white">
                    <User className="h-4 w-4" />
                  </div>
                )}
              </div>
            ))
          )}

          {sending && (
            <div className="flex gap-3 justify-start">
              <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-[#2563EB] text-white">
                <Bot className="h-4 w-4 animate-pulse" />
              </div>
              <div className="rounded-2xl bg-slate-100 dark:bg-slate-800 px-4 py-3 text-sm text-slate-500 flex items-center gap-2">
                <span className="h-2 w-2 rounded-full bg-[#2563EB] animate-bounce" />
                <span className="h-2 w-2 rounded-full bg-[#06B6D4] animate-bounce [animation-delay:0.15s]" />
                <span className="h-2 w-2 rounded-full bg-[#2563EB] animate-bounce [animation-delay:0.3s]" />
                <span className="text-xs ml-1">Ollama ({selectedModel || "llama3.2"}) is analyzing...</span>
              </div>
            </div>
          )}
          <div ref={chatEndRef} />
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            sendMessage();
          }}
          className="border-t border-slate-200 dark:border-slate-800 p-4 flex gap-2"
        >
          <input
            type="text"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder={
              selectedId
                ? "Ask DataDoctor AI about your selected dataset..."
                : "Ask a general data science or EDA question..."
            }
            className="flex-1 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-4 py-2.5 text-sm focus:border-[#2563EB] focus:outline-none"
          />
          <button
            type="submit"
            disabled={!question.trim() || sending || statusValue !== "CONNECTED"}
            className="inline-flex items-center gap-2 rounded-xl bg-[#2563EB] px-5 py-2.5 text-sm font-semibold text-white hover:bg-blue-700 disabled:opacity-50"
          >
            <Send className="h-4 w-4" /> {sending ? "Thinking..." : "Send"}
          </button>
        </form>
      </div>
    </div>
  );
}
