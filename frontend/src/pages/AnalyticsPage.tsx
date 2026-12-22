import { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiClient, ApiClientError } from "../api/client";
import { AppLayout } from "../components/AppLayout";
import { useAuth } from "../context/AuthContext";
import type { ActivityLog, DashboardStats } from "../types/api";

const PIE_COLORS = ["#8b5cf6", "#22d3ee", "#10b981", "#f59e0b", "#ec4899"];

export function AnalyticsPage() {
  const { token } = useAuth();
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [logs, setLogs] = useState<ActivityLog[]>([]);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadAnalytics = async () => {
    if (!token) return;
    setLoading(true);
    setError(null);
    try {
      const [dash, logRes] = await Promise.all([
        apiClient.getDashboard(token),
        apiClient.listActivityLogs(token, page, 10),
      ]);
      setStats(dash);
      setLogs(logRes.items);
      setTotalPages(Math.max(1, logRes.total_pages));
    } catch (err) {
      setError(err instanceof ApiClientError ? err.message : "Failed to load analytics.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAnalytics();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token, page]);

  const categoryData =
    stats?.category_breakdown.map((c) => ({
      name: c.category,
      units: c.total_units,
      value: Number(c.total_value),
    })) ?? [];

  return (
    <AppLayout
      title="Analytics & Audit Logs"
      subtitle="Category breakdown charts and immutable PostgreSQL workspace activity trail"
    >
      {error && (
        <div className="alert-banner alert-error">
          <span>{error}</span>
        </div>
      )}

      {loading && !stats ? (
        <div className="glass-card" style={{ padding: "48px", display: "grid", placeItems: "center" }}>
          <div className="spinner" />
        </div>
      ) : (
        <>
          <div className="two-col-grid">
            <div className="glass-card" style={{ padding: "20px" }}>
              <h3 className="font-display" style={{ margin: "0 0 12px", fontSize: "1rem" }}>
                Units On Hand by Category
              </h3>
              <div style={{ width: "100%", height: 250 }}>
                <ResponsiveContainer>
                  <BarChart data={categoryData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.14)" />
                    <XAxis dataKey="name" stroke="#a2b0d4" fontSize={12} />
                    <YAxis stroke="#a2b0d4" fontSize={12} />
                    <Tooltip
                      contentStyle={{
                        background: "#0a1022",
                        border: "1px solid rgba(34,211,238,0.4)",
                        borderRadius: "10px",
                      }}
                    />
                    <Bar dataKey="units" fill="#22d3ee" radius={[6, 6, 0, 0]} name="Units" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="glass-card" style={{ padding: "20px" }}>
              <h3 className="font-display" style={{ margin: "0 0 12px", fontSize: "1rem" }}>
                Value Distribution ($)
              </h3>
              <div style={{ width: "100%", height: 250 }}>
                <ResponsiveContainer>
                  <PieChart>
                    <Pie
                      data={categoryData}
                      dataKey="value"
                      nameKey="name"
                      cx="50%"
                      cy="50%"
                      outerRadius={88}
                      label
                    >
                      {categoryData.map((entry, idx) => (
                        <Cell key={entry.name} fill={PIE_COLORS[idx % PIE_COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip
                      contentStyle={{
                        background: "#0a1022",
                        border: "1px solid rgba(139,92,246,0.4)",
                        borderRadius: "10px",
                      }}
                    />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          <div className="glass-card" style={{ padding: "20px" }}>
            <h3 className="font-display" style={{ margin: "0 0 14px", fontSize: "1.02rem" }}>
              Workspace Activity History
            </h3>
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Timestamp</th>
                    <th>Action</th>
                    <th>Entity</th>
                    <th>Summary</th>
                  </tr>
                </thead>
                <tbody>
                  {logs.map((log) => (
                    <tr key={log.id}>
                      <td style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>
                        {new Date(log.created_at).toLocaleString()}
                      </td>
                      <td>
                        <span className="badge badge-violet">{log.action}</span>
                      </td>
                      <td className="font-mono" style={{ fontSize: "0.8rem" }}>
                        {log.entity_type}
                        {log.entity_id ? ` #${log.entity_id}` : ""}
                      </td>
                      <td>{log.summary}</td>
                    </tr>
                  ))}
                  {logs.length === 0 && (
                    <tr>
                      <td colSpan={4} style={{ textAlign: "center", color: "var(--text-muted)" }}>
                        No activity logs recorded yet.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>

            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                marginTop: "14px",
                fontSize: "0.84rem",
                color: "var(--text-secondary)",
              }}
            >
              <span>
                Page {page} of {totalPages}
              </span>
              <div style={{ display: "flex", gap: "8px" }}>
                <button
                  type="button"
                  className="btn btn-ghost btn-sm"
                  disabled={page <= 1}
                  onClick={() => setPage((p) => p - 1)}
                >
                  Previous
                </button>
                <button
                  type="button"
                  className="btn btn-ghost btn-sm"
                  disabled={page >= totalPages}
                  onClick={() => setPage((p) => p + 1)}
                >
                  Next
                </button>
              </div>
            </div>
          </div>
        </>
      )}
    </AppLayout>
  );
}
