import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  ArrowRight,
  Boxes,
  Cpu,
  Database,
  Layers,
  Lock,
  Play,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { Warehouse3D } from "../components/Warehouse3D";
import { useAuth } from "../context/AuthContext";
import { ApiClientError } from "../api/client";

export function LandingPage() {
  const { user, tryDemo } = useAuth();
  const navigate = useNavigate();
  const [demoLoading, setDemoLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleTryDemo = async () => {
    setError(null);
    setDemoLoading(true);
    try {
      await tryDemo("admin");
      navigate("/app/dashboard");
    } catch (err) {
      setError(
        err instanceof ApiClientError
          ? err.message
          : "Unable to launch demo workspace. Verify FastAPI backend is running."
      );
    } finally {
      setDemoLoading(false);
    }
  };

  return (
    <div className="landing-shell">
      <nav className="landing-nav">
        <div className="brand-lockup">
          <div className="brand-orb">
            <Boxes size={18} />
          </div>
          <span>StockPilot AI</span>
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: "12px" }}>
          {user ? (
            <Link to="/app/dashboard" className="btn btn-primary">
              Open Workspace <ArrowRight size={16} />
            </Link>
          ) : (
            <>
              <Link to="/auth?mode=login" className="btn btn-ghost">
                Sign In
              </Link>
              <Link to="/auth?mode=register" className="btn btn-primary">
                Create Workspace
              </Link>
            </>
          )}
        </div>
      </nav>

      <section className="hero-grid">
        <div>
          <span className="badge badge-violet">
            <Sparkles size={13} /> Intelligent Inventory & Order OS
          </span>
          <h1 className="hero-title">
            Command Your <span className="gradient-text">3D Supply Chain</span> in Real Time.
          </h1>
          <p
            style={{
              color: "var(--text-secondary)",
              fontSize: "1.05rem",
              lineHeight: 1.65,
              maxWidth: "560px",
              marginBottom: "26px",
            }}
          >
            StockPilot AI unifies multi-tenant PostgreSQL inventory control, atomic stock
            transactions, purchase order approvals, and automated replenishment intelligence
            inside an interactive obsidian-midnight workspace.
          </p>

          {error && (
            <div className="alert-banner alert-error" style={{ marginBottom: "18px" }}>
              <span>{error}</span>
            </div>
          )}

          <div style={{ display: "flex", flexWrap: "wrap", gap: "12px", marginBottom: "28px" }}>
            <button
              type="button"
              className="btn btn-cyan"
              onClick={handleTryDemo}
              disabled={demoLoading}
            >
              {demoLoading ? <span className="spinner" /> : <Play size={16} />}
              {demoLoading ? "Provisioning Demo..." : "Try Live Demo"}
            </button>

            <Link to="/auth?mode=register" className="btn btn-primary">
              Launch Free Workspace <ArrowRight size={16} />
            </Link>

            <Link to="/auth?mode=login" className="btn btn-ghost">
              Sign In
            </Link>
          </div>

          <div
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(3, minmax(0, 1fr))",
              gap: "12px",
            }}
          >
            <div className="glass-card" style={{ padding: "14px" }}>
              <Lock size={17} color="#8b5cf6" />
              <div style={{ fontWeight: 600, fontSize: "0.86rem", marginTop: "8px" }}>
                Tenant Isolation
              </div>
              <div style={{ fontSize: "0.76rem", color: "var(--text-muted)", marginTop: "3px" }}>
                Strict workspace-scoped queries & RBAC
              </div>
            </div>
            <div className="glass-card" style={{ padding: "14px" }}>
              <Database size={17} color="#22d3ee" />
              <div style={{ fontWeight: 600, fontSize: "0.86rem", marginTop: "8px" }}>
                Atomic Stock
              </div>
              <div style={{ fontSize: "0.76rem", color: "var(--text-muted)", marginTop: "3px" }}>
                Row-locked PostgreSQL transactions
              </div>
            </div>
            <div className="glass-card" style={{ padding: "14px" }}>
              <Cpu size={17} color="#10b981" />
              <div style={{ fontWeight: 600, fontSize: "0.86rem", marginTop: "8px" }}>
                AI Copilot Ready
              </div>
              <div style={{ fontSize: "0.76rem", color: "var(--text-muted)", marginTop: "3px" }}>
                Advisory replenishment & RAG-ready
              </div>
            </div>
          </div>
        </div>

        <Warehouse3D />
      </section>

      <section
        style={{
          maxWidth: "1320px",
          width: "100%",
          margin: "0 auto 48px",
          padding: "0 32px",
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(260px, 1fr))",
          gap: "18px",
        }}
      >
        <div className="glass-card glass-card-interactive" style={{ padding: "22px" }}>
          <Layers size={20} color="#22d3ee" />
          <h3 className="font-display" style={{ margin: "12px 0 6px" }}>
            3D Shelf Digital Twin
          </h3>
          <p style={{ margin: 0, fontSize: "0.86rem", color: "var(--text-secondary)", lineHeight: 1.55 }}>
            Inspect glowing inventory shelves in Three.js with real-time low-stock pulses and
            automatic 2D fallback when WebGL is unavailable.
          </p>
        </div>

        <div className="glass-card glass-card-interactive" style={{ padding: "22px" }}>
          <ShieldCheck size={20} color="#8b5cf6" />
          <h3 className="font-display" style={{ margin: "12px 0 6px" }}>
            Approval & Receiving Flow
          </h3>
          <p style={{ margin: 0, fontSize: "0.86rem", color: "var(--text-secondary)", lineHeight: 1.55 }}>
            Employees submit purchase requests, Admins approve or reject, and receiving
            atomically increments PostgreSQL SKU quantities.
          </p>
        </div>

        <div className="glass-card glass-card-interactive" style={{ padding: "22px" }}>
          <Sparkles size={20} color="#10b981" />
          <h3 className="font-display" style={{ margin: "12px 0 6px" }}>
            Advisory Replenishment
          </h3>
          <p style={{ margin: 0, fontSize: "0.86rem", color: "var(--text-secondary)", lineHeight: 1.55 }}>
            Automated low-stock detection calculates recommended reorder quantities and estimated
            spend without ever placing unapproved real orders.
          </p>
        </div>
      </section>
    </div>
  );
}
