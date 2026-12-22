import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { AlertTriangle, ShieldAlert, Sparkles } from "lucide-react";
import { apiClient, ApiClientError } from "../api/client";
import { AppLayout } from "../components/AppLayout";
import { useAuth } from "../context/AuthContext";
import type { RecommendationsResponse } from "../types/api";

export function RecommendationsPage() {
  const { token } = useAuth();
  const navigate = useNavigate();
  const [data, setData] = useState<RecommendationsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadRecommendations = async () => {
    if (!token) return;
    setLoading(true);
    setError(null);
    try {
      const res = await apiClient.getRecommendations(token);
      setData(res);
    } catch (err) {
      setError(err instanceof ApiClientError ? err.message : "Failed to load recommendations.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadRecommendations();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token]);

  return (
    <AppLayout
      title="Low-Stock Alerts & Replenishment"
      subtitle="Automated advisory reorder calculations from live PostgreSQL thresholds"
    >
      {error && (
        <div className="alert-banner alert-error">
          <span>{error}</span>
        </div>
      )}

      {data && (
        <div className="alert-banner alert-info">
          <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
            <ShieldAlert size={18} color="#22d3ee" />
            <span>{data.advisory_notice}</span>
          </div>
          <span className="badge badge-cyan">
            Est. Total: ${Number(data.total_estimated_cost).toLocaleString(undefined, { minimumFractionDigits: 2 })}
          </span>
        </div>
      )}

      <div className="glass-card" style={{ padding: "8px 0" }}>
        {loading ? (
          <div style={{ padding: "40px", display: "grid", placeItems: "center" }}>
            <div className="spinner" />
          </div>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>SKU</th>
                  <th>Product</th>
                  <th>On Hand / Min</th>
                  <th>Target</th>
                  <th>Recommended Qty</th>
                  <th>Est. Cost</th>
                  <th>Urgency</th>
                  <th>Suggested Vendor</th>
                </tr>
              </thead>
              <tbody>
                {data?.recommendations.map((rec) => (
                  <tr key={rec.product_id}>
                    <td className="font-mono" style={{ color: "#22d3ee", fontSize: "0.8rem" }}>
                      {rec.sku}
                    </td>
                    <td style={{ fontWeight: 600 }}>{rec.product_name}</td>
                    <td>
                      {rec.current_quantity} / {rec.reorder_threshold}
                    </td>
                    <td>{rec.target_stock_level}</td>
                    <td style={{ fontWeight: 700, color: "#c4b5fd" }}>
                      +{rec.recommended_order_quantity}
                    </td>
                    <td>${rec.estimated_cost}</td>
                    <td>
                      <span
                        className={
                          rec.urgency === "critical"
                            ? "badge badge-danger"
                            : rec.urgency === "high"
                            ? "badge badge-warn"
                            : "badge badge-cyan"
                        }
                      >
                        <AlertTriangle size={12} /> {rec.urgency.toUpperCase()}
                      </span>
                    </td>
                    <td>{rec.suggested_supplier_name ?? "Unassigned"}</td>
                  </tr>
                ))}
                {(!data || data.recommendations.length === 0) && (
                  <tr>
                    <td colSpan={8} style={{ textAlign: "center", color: "var(--text-muted)", padding: "28px" }}>
                      All SKUs are above their reorder thresholds.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <div style={{ display: "flex", justifyContent: "flex-end" }}>
        <button type="button" className="btn btn-primary" onClick={() => navigate("/app/orders")}>
          <Sparkles size={16} /> Go to Purchase Orders to Create Request
        </button>
      </div>
    </AppLayout>
  );
}
