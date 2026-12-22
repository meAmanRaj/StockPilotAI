import React, { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { ArrowLeft, Boxes, Play } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { ApiClientError } from "../api/client";

export function AuthPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const mode = searchParams.get("mode") === "register" ? "register" : "login";

  const { login, register, tryDemo } = useAuth();
  const navigate = useNavigate();

  const [workspaceName, setWorkspaceName] = useState("");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [demoLoading, setDemoLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const switchMode = (nextMode: "login" | "register") => {
    setError(null);
    setSearchParams({ mode: nextMode });
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      if (mode === "register") {
        await register(workspaceName, fullName, email, password);
      } else {
        await login(email, password);
      }
      navigate("/app/dashboard");
    } catch (err) {
      setError(err instanceof ApiClientError ? err.message : "Authentication request failed.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleTryDemo = async () => {
    setError(null);
    setDemoLoading(true);
    try {
      await tryDemo("admin");
      navigate("/app/dashboard");
    } catch (err) {
      setError(err instanceof ApiClientError ? err.message : "Failed to start demo workspace.");
    } finally {
      setDemoLoading(false);
    }
  };

  return (
    <div
      style={{
        minHeight: "100vh",
        display: "grid",
        placeItems: "center",
        padding: "24px",
      }}
    >
      <div className="glass-card" style={{ width: "100%", maxWidth: "460px", padding: "30px" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "20px" }}>
          <Link to="/" className="brand-lockup">
            <div className="brand-orb">
              <Boxes size={18} />
            </div>
            <span>StockPilot AI</span>
          </Link>
          <Link to="/" className="btn btn-ghost btn-sm">
            <ArrowLeft size={14} /> Home
          </Link>
        </div>

        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "8px", marginBottom: "22px" }}>
          <button
            type="button"
            className={`btn ${mode === "login" ? "btn-primary" : "btn-ghost"}`}
            onClick={() => switchMode("login")}
          >
            Sign In
          </button>
          <button
            type="button"
            className={`btn ${mode === "register" ? "btn-primary" : "btn-ghost"}`}
            onClick={() => switchMode("register")}
          >
            Create Workspace
          </button>
        </div>

        {error && (
          <div className="alert-banner alert-error" style={{ marginBottom: "16px" }}>
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} style={{ display: "flex", flexDirection: "column", gap: "14px" }}>
          {mode === "register" && (
            <>
              <div>
                <label className="field-label" htmlFor="workspace-name">
                  Workspace Name
                </label>
                <input
                  id="workspace-name"
                  className="input"
                  value={workspaceName}
                  onChange={(e) => setWorkspaceName(e.target.value)}
                  placeholder="e.g. Apex Fulfillment"
                  required
                  minLength={2}
                />
              </div>
              <div>
                <label className="field-label" htmlFor="full-name">
                  Full Name
                </label>
                <input
                  id="full-name"
                  className="input"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="Jane Doe"
                  required
                  minLength={2}
                />
              </div>
            </>
          )}

          <div>
            <label className="field-label" htmlFor="auth-email">
              Work Email
            </label>
            <input
              id="auth-email"
              type="email"
              className="input"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="name@company.com"
              required
            />
          </div>

          <div>
            <label className="field-label" htmlFor="auth-password">
              Password
            </label>
            <input
              id="auth-password"
              type="password"
              className="input"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Minimum 8 characters"
              required
              minLength={mode === "register" ? 8 : 1}
            />
          </div>

          <button type="submit" className="btn btn-primary" disabled={submitting}>
            {submitting ? <span className="spinner" /> : null}
            {submitting
              ? "Authenticating..."
              : mode === "register"
              ? "Register & Launch Workspace"
              : "Sign In"}
          </button>
        </form>

        <div
          style={{
            marginTop: "20px",
            paddingTop: "18px",
            borderTop: "1px solid var(--border-subtle)",
            textAlign: "center",
          }}
        >
          <p style={{ fontSize: "0.8rem", color: "var(--text-muted)", margin: "0 0 10px" }}>
            Want to explore pre-populated PostgreSQL data immediately?
          </p>
          <button
            type="button"
            className="btn btn-cyan"
            style={{ width: "100%" }}
            onClick={handleTryDemo}
            disabled={demoLoading}
          >
            {demoLoading ? <span className="spinner" /> : <Play size={15} />}
            {demoLoading ? "Loading Demo Workspace..." : "Try Demo Workspace"}
          </button>
        </div>
      </div>
    </div>
  );
}
