import React, { useEffect, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { Bot, Database, RefreshCw, Send, Sparkles } from "lucide-react";
import { apiClient, ApiClientError } from "../api/client";
import { AppLayout } from "../components/AppLayout";
import { useAuth } from "../context/AuthContext";
import type { AiStatusResponse, RagSourceItem } from "../types/api";

interface ChatMessage {
  id: string;
  role: "assistant" | "user";
  content: string;
  sources?: RagSourceItem[];
  model?: string;
}

const SUGGESTED_PROMPTS = [
  "Which products are currently low or out of stock, and who supplies them?",
  "Summarize our pending and approved purchase orders.",
  "What replenishment orders do you recommend right now and what is the estimated cost?",
];

export function AssistantPage() {
  const { token } = useAuth();
  const [aiStatus, setAiStatus] = useState<AiStatusResponse | null>(null);
  const [syncing, setSyncing] = useState(false);
  const [syncMessage, setSyncMessage] = useState<string | null>(null);

  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: "welcome",
      role: "assistant",
      content:
        "Hello! I am the StockPilot AI Copilot powered by Gemini and PostgreSQL pgvector RAG. Ask me anything about your workspace's products, suppliers, purchase orders, or replenishment priorities.",
    },
  ]);
  const [input, setInput] = useState("");
  const [thinking, setThinking] = useState(false);

  const loadStatus = async () => {
    if (!token) return;
    try {
      const st = await apiClient.getAiStatus(token);
      setAiStatus(st);
    } catch {
      // ignore status probe errors on initial mount
    }
  };

  useEffect(() => {
    loadStatus();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token]);

  const handleSync = async () => {
    if (!token || syncing) return;
    setSyncing(true);
    setSyncMessage(null);
    try {
      const res = await apiClient.syncAiKnowledge(token);
      setSyncMessage(
        `Synced ${res.total_documents} workspace documents into pgvector (${res.newly_embedded} newly embedded, ${res.unchanged} unchanged).`
      );
      await loadStatus();
    } catch (err) {
      setSyncMessage(
        err instanceof ApiClientError ? err.message : "Failed to sync pgvector knowledge base."
      );
    } finally {
      setSyncing(false);
    }
  };

  const sendMessage = async (text: string) => {
    const trimmed = text.trim();
    if (!trimmed || thinking || !token) return;

    const userMsg: ChatMessage = {
      id: `u-${Date.now()}`,
      role: "user",
      content: trimmed,
    };
    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setThinking(true);

    try {
      const reply = await apiClient.askCopilot(token, trimmed);
      setMessages((prev) => [
        ...prev,
        {
          id: `a-${Date.now()}`,
          role: "assistant",
          content: reply.answer,
          sources: reply.sources,
          model: reply.model,
        },
      ]);
      await loadStatus();
    } catch (err) {
      const errText =
        err instanceof ApiClientError
          ? err.message
          : "Unable to reach the Gemini + pgvector Copilot right now.";
      setMessages((prev) => [
        ...prev,
        {
          id: `e-${Date.now()}`,
          role: "assistant",
          content: errText,
        },
      ]);
    } finally {
      setThinking(false);
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    sendMessage(input);
  };

  return (
    <AppLayout
      title="AI Copilot (Gemini + pgvector RAG)"
      subtitle="Semantic retrieval over PostgreSQL workspace data with Gemini grounded reasoning"
    >
      <div className="alert-banner alert-info" style={{ flexWrap: "wrap" }}>
        <div style={{ display: "flex", alignItems: "center", gap: "10px", flexWrap: "wrap" }}>
          <Sparkles size={18} color="#22d3ee" />
          <span>
            Model: <strong>{aiStatus?.chat_model ?? "gemini-3.5-flash-lite"}</strong> · Embeddings:{" "}
            <strong>{aiStatus?.embedding_model ?? "gemini-embedding-001"}</strong> · Indexed in
            pgvector: <strong>{aiStatus?.indexed_documents ?? 0} docs</strong>
          </span>
        </div>
        <button
          type="button"
          className="btn btn-ghost btn-sm"
          onClick={handleSync}
          disabled={syncing}
        >
          <RefreshCw size={14} />
          {syncing ? "Indexing..." : "Sync pgvector Index"}
        </button>
      </div>

      {syncMessage && (
        <div className="glass-card" style={{ padding: "10px 14px", fontSize: "0.84rem", color: "#67e8f9" }}>
          {syncMessage}
        </div>
      )}

      <div
        className="glass-card"
        style={{
          padding: "20px",
          display: "flex",
          flexDirection: "column",
          gap: "16px",
          minHeight: "500px",
        }}
      >
        <div style={{ display: "flex", flexWrap: "wrap", gap: "8px" }}>
          {SUGGESTED_PROMPTS.map((prompt) => (
            <button
              key={prompt}
              type="button"
              className="btn btn-ghost btn-sm"
              onClick={() => sendMessage(prompt)}
              disabled={thinking}
            >
              {prompt}
            </button>
          ))}
        </div>

        <div
          style={{
            flex: 1,
            display: "flex",
            flexDirection: "column",
            gap: "12px",
            overflowY: "auto",
            maxHeight: "420px",
            paddingRight: "4px",
          }}
        >
          {messages.map((m) => (
            <div
              key={m.id}
              style={{
                alignSelf: m.role === "user" ? "flex-end" : "flex-start",
                maxWidth: "85%",
                padding: "12px 16px",
                borderRadius: "14px",
                whiteSpace: "pre-line",
                fontSize: "0.9rem",
                lineHeight: 1.58,
                background:
                  m.role === "user"
                    ? "linear-gradient(135deg, rgba(139,92,246,0.35), rgba(34,211,238,0.2))"
                    : "rgba(10, 16, 34, 0.88)",
                border:
                  m.role === "user"
                    ? "1px solid rgba(34,211,238,0.35)"
                    : "1px solid rgba(139,92,246,0.25)",
              }}
            >
              {m.role === "assistant" && (
                <div
                  style={{
                    display: "flex",
                    alignItems: "center",
                    gap: "6px",
                    marginBottom: "6px",
                    fontSize: "0.75rem",
                    color: "#22d3ee",
                    fontWeight: 600,
                  }}
                >
                  <Bot size={14} /> StockPilot Copilot {m.model ? `(${m.model})` : ""}
                </div>
              )}
              {m.role === "assistant" ? (
                <div className="markdown-body">
                  <ReactMarkdown remarkPlugins={[remarkGfm]}>{m.content}</ReactMarkdown>
                </div>
              ) : (
                <div>{m.content}</div>
              )}

              {m.sources && m.sources.length > 0 && (
                <div
                  style={{
                    marginTop: "10px",
                    paddingTop: "8px",
                    borderTop: "1px solid rgba(148,163,184,0.16)",
                    display: "flex",
                    flexWrap: "wrap",
                    gap: "6px",
                  }}
                >
                  <span style={{ fontSize: "0.72rem", color: "var(--text-muted)", display: "inline-flex", alignItems: "center", gap: "4px" }}>
                    <Database size={11} /> Retrieved pgvector sources:
                  </span>
                  {m.sources.map((src) => (
                    <span
                      key={`${src.source_type}-${src.source_id}`}
                      className="badge badge-violet"
                      style={{ fontSize: "0.7rem" }}
                    >
                      {src.title} ({Math.round(src.similarity_score * 100)}%)
                    </span>
                  ))}
                </div>
              )}
            </div>
          ))}
          {thinking && (
            <div style={{ display: "flex", alignItems: "center", gap: "8px", color: "var(--text-muted)", fontSize: "0.85rem" }}>
              <div className="spinner" /> Retrieving pgvector context & generating Gemini response...
            </div>
          )}
        </div>

        <form onSubmit={handleSubmit} style={{ display: "flex", gap: "10px" }}>
          <input
            className="input"
            placeholder="Ask about low stock, suppliers, purchase orders, or replenishment..."
            value={input}
            onChange={(e) => setInput(e.target.value)}
          />
          <button type="submit" className="btn btn-primary" disabled={thinking || !input.trim()}>
            <Send size={16} /> Send
          </button>
        </form>
      </div>
    </AppLayout>
  );
}
