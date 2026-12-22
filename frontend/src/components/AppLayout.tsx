import React, { useState } from "react";
import { NavLink, useNavigate } from "react-router-dom";
import {
  Activity,
  Bot,
  Boxes,
  ClipboardList,
  LayoutDashboard,
  LogOut,
  Menu,
  Package,
  ShieldCheck,
  Sparkles,
  Truck,
  Users,
  X,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";

interface NavItem {
  to: string;
  label: string;
  icon: React.ReactNode;
  adminOnly?: boolean;
}

const NAV_ITEMS: NavItem[] = [
  { to: "/app/dashboard", label: "Dashboard & 3D Twin", icon: <LayoutDashboard size={18} /> },
  { to: "/app/products", label: "Products & Stock", icon: <Package size={18} /> },
  { to: "/app/suppliers", label: "Suppliers", icon: <Truck size={18} /> },
  { to: "/app/orders", label: "Purchase Orders", icon: <ClipboardList size={18} /> },
  { to: "/app/recommendations", label: "Low-Stock & Alerts", icon: <Sparkles size={18} /> },
  { to: "/app/analytics", label: "Analytics & Logs", icon: <Activity size={18} /> },
  { to: "/app/assistant", label: "AI Copilot (RAG)", icon: <Bot size={18} /> },
  { to: "/app/team", label: "Team & Roles", icon: <Users size={18} />, adminOnly: true },
];

export function AppLayout({
  title,
  subtitle,
  children,
}: {
  title: string;
  subtitle?: string;
  children: React.ReactNode;
}) {
  const { user, workspace, isAdmin, logout } = useAuth();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const visibleNav = NAV_ITEMS.filter((item) => !item.adminOnly || isAdmin);

  const handleLogout = () => {
    logout();
    navigate("/");
  };

  return (
    <div className="app-shell">
      <aside className={`sidebar ${sidebarOpen ? "sidebar-open" : ""}`}>
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
          <div className="brand-lockup">
            <div className="brand-orb">
              <Boxes size={18} />
            </div>
            <span>StockPilot AI</span>
          </div>
          <button
            type="button"
            className="btn btn-ghost btn-sm mobile-menu-btn"
            onClick={() => setSidebarOpen(false)}
            aria-label="Close navigation"
          >
            <X size={16} />
          </button>
        </div>

        <div
          className="glass-card"
          style={{ padding: "12px", background: "rgba(139, 92, 246, 0.08)" }}
        >
          <div style={{ fontSize: "0.72rem", color: "var(--text-muted)", textTransform: "uppercase" }}>
            Active Workspace
          </div>
          <div style={{ fontWeight: 600, fontSize: "0.9rem", marginTop: "3px" }}>
            {workspace?.name ?? `Workspace #${user?.workspace_id ?? ""}`}
          </div>
          <div style={{ display: "flex", gap: "6px", marginTop: "8px", flexWrap: "wrap" }}>
            <span className={isAdmin ? "badge badge-violet" : "badge badge-cyan"}>
              <ShieldCheck size={12} /> {user?.role?.toUpperCase()}
            </span>
            {workspace?.is_demo && <span className="badge badge-warn">Demo Sandbox</span>}
          </div>
        </div>

        <nav className="nav-list" aria-label="Workspace navigation">
          {visibleNav.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              onClick={() => setSidebarOpen(false)}
              className={({ isActive }) => `nav-link ${isActive ? "nav-link-active" : ""}`}
            >
              {item.icon}
              <span>{item.label}</span>
            </NavLink>
          ))}
        </nav>

        <div style={{ borderTop: "1px solid var(--border-subtle)", paddingTop: "14px" }}>
          <div style={{ fontSize: "0.84rem", fontWeight: 600 }}>{user?.full_name}</div>
          <div style={{ fontSize: "0.75rem", color: "var(--text-muted)", marginBottom: "10px" }}>
            {user?.email}
          </div>
          <button
            type="button"
            className="btn btn-ghost"
            style={{ width: "100%" }}
            onClick={handleLogout}
          >
            <LogOut size={16} />
            Sign Out
          </button>
        </div>
      </aside>

      <div className="main-area">
        <header className="topbar">
          <div style={{ display: "flex", alignItems: "center", gap: "12px" }}>
            <button
              type="button"
              className="btn btn-ghost btn-sm mobile-menu-btn"
              onClick={() => setSidebarOpen(true)}
              aria-label="Open navigation"
            >
              <Menu size={18} />
            </button>
            <div>
              <h1 className="font-display" style={{ margin: 0, fontSize: "1.28rem" }}>
                {title}
              </h1>
              {subtitle && (
                <p style={{ margin: "2px 0 0", fontSize: "0.82rem", color: "var(--text-secondary)" }}>
                  {subtitle}
                </p>
              )}
            </div>
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
            <span className="badge badge-ok">PostgreSQL Live</span>
          </div>
        </header>

        <main className="page-content">{children}</main>
      </div>
    </div>
  );
}
