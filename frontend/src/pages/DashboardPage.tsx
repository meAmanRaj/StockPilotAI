import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  ClipboardList,
  DollarSign,
  Package,
  RefreshCw,
  Truck,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiClient, ApiClientError } from "../api/client";
import { AppLayout } from "../components/AppLayout";
import { Warehouse3D } from "../components/Warehouse3D";
import { useAuth } from "../context/AuthContext";
import type { DashboardStats, Product } from "../types/api";

export function DashboardPage() {
  const { token } = useAuth();
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [products, setProducts] = useState<Product[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadData = async () => {
    if (!token) return;
    setLoading(true);
    setError(null);
    try {
      const [dash, prodRes] = await Promise.all([
        apiClient.getDashboard(token),
        apiClient.listProducts(token, { page: 1, pageSize: 12 }),
      ]);
      setStats(dash);
      setProducts(prodRes.items);
    } catch (err) {
      setError(err instanceof ApiClientError ? err.message : "Failed to load dashboard.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token]);

  const chartData =
    stats?.category_breakdown.map((c) => ({
      category: c.category,
      units: c.total_units,
      value: Number(c.total_value),
    })) ?? [];

  return (
    <AppLayout
      title="Workspace Command Center"
      subtitle="Live PostgreSQL inventory metrics and interactive 3D warehouse twin"
    >
      {error && (
        <div className="alert-banner alert-error">
          <span>{error}</span>
          <button type="button" className="btn btn-ghost btn-sm" onClick={loadData}>
            Retry
          </button>
        </div>
      )}

      <div style={{ display: "flex", justifyContent: "flex-end" }}>
        <button type="button" className="btn btn-ghost btn-sm" onClick={loadData} disabled={loading}>
          <RefreshCw size={14} /> Refresh Live Data
        </button>
      </div>

      {loading && !stats ? (
        <div className="glass-card" style={{ padding: "48px", display: "grid", placeItems: "center" }}>
          <div className="spinner" />
        </div>
      ) : (
        <>
          <div className="kpi-grid">
            <div className="glass-card glass-card-interactive" style={{ padding: "18px" }}>
              <div style={{ display: "flex", justifyContent: "space-between", color: "var(--text-muted)" }}>
                <span style={{ fontSize: "0.8rem" }}>Inventory Value</span>
                <DollarSign size={17} color="#22d3ee" />
              </div>
              <div className="font-display" style={{ fontSize: "1.75rem", fontWeight: 700, marginTop: "8px" }}>
                ${Number(stats?.total_inventory_value ?? 0).toLocaleString(undefined, { minimumFractionDigits: 2 })}
              </div>
              <div style={{ fontSize: "0.78rem", color: "var(--text-secondary)", marginTop: "4px" }}>
                {stats?.total_inventory_units ?? 0} total units across {stats?.total_products ?? 0} SKUs
              </div>
            </div>

            <div className="glass-card glass-card-interactive" style={{ padding: "18px" }}>
              <div style={{ display: "flex", justifyContent: "space-between", color: "var(--text-muted)" }}>
                <span style={{ fontSize: "0.8rem" }}>Low-Stock Alerts</span>
                <AlertTriangle size={17} color="#f59e0b" />
              </div>
              <div className="font-display" style={{ fontSize: "1.75rem", fontWeight: 700, marginTop: "8px" }}>
                {stats?.low_stock_count ?? 0}
              </div>
              <div style={{ fontSize: "0.78rem", color: "#fda4af", marginTop: "4px" }}>
                {stats?.out_of_stock_count ?? 0} out of stock ·{" "}
                <Link to="/app/recommendations" style={{ color: "#22d3ee", textDecoration: "underline" }}>
                  View Alerts
                </Link>
              </div>
            </div>

            <div className="glass-card glass-card-interactive" style={{ padding: "18px" }}>
              <div style={{ display: "flex", justifyContent: "space-between", color: "var(--text-muted)" }}>
                <span style={{ fontSize: "0.8rem" }}>Purchase Orders</span>
                <ClipboardList size={17} color="#8b5cf6" />
              </div>
              <div className="font-display" style={{ fontSize: "1.75rem", fontWeight: 700, marginTop: "8px" }}>
                {(stats?.pending_orders_count ?? 0) + (stats?.approved_orders_count ?? 0)} Active
              </div>
              <div style={{ fontSize: "0.78rem", color: "var(--text-secondary)", marginTop: "4px" }}>
                {stats?.pending_orders_count ?? 0} pending · {stats?.approved_orders_count ?? 0} awaiting receipt
              </div>
            </div>

            <div className="glass-card glass-card-interactive" style={{ padding: "18px" }}>
              <div style={{ display: "flex", justifyContent: "space-between", color: "var(--text-muted)" }}>
                <span style={{ fontSize: "0.8rem" }}>Suppliers & Spend</span>
                <Truck size={17} color="#10b981" />
              </div>
              <div className="font-display" style={{ fontSize: "1.75rem", fontWeight: 700, marginTop: "8px" }}>
                {stats?.total_suppliers ?? 0} Vendors
              </div>
              <div style={{ fontSize: "0.78rem", color: "var(--text-secondary)", marginTop: "4px" }}>
                ${Number(stats?.received_orders_spend ?? 0).toLocaleString()} received spend
              </div>
            </div>
          </div>

          <Warehouse3D
            products={products}
            title="Live Workspace 3D Warehouse"
            subtitle={`Synced with ${products.length} PostgreSQL product nodes · Click any node to inspect`}
          />

          <div className="two-col-grid">
            <div className="glass-card" style={{ padding: "20px" }}>
              <h3 className="font-display" style={{ margin: "0 0 14px", fontSize: "1.02rem" }}>
                Inventory Value by Category
              </h3>
              {chartData.length === 0 ? (
                <p style={{ color: "var(--text-muted)", fontSize: "0.88rem" }}>
                  No products in this workspace yet. Add a product to visualize category metrics.
                </p>
              ) : (
                <div style={{ width: "100%", height: 250 }}>
                  <ResponsiveContainer>
                    <BarChart data={chartData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.14)" />
                      <XAxis dataKey="category" stroke="#a2b0d4" fontSize={12} />
                      <YAxis stroke="#a2b0d4" fontSize={12} />
                      <Tooltip
                        contentStyle={{
                          background: "#0a1022",
                          border: "1px solid rgba(139,92,246,0.4)",
                          borderRadius: "10px",
                          color: "#f3f6ff",
                        }}
                      />
                      <Bar dataKey="value" fill="#8b5cf6" radius={[6, 6, 0, 0]} name="Value ($)" />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              )}
            </div>

            <div className="glass-card" style={{ padding: "20px" }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "14px" }}>
                <h3 className="font-display" style={{ margin: 0, fontSize: "1.02rem" }}>
                  Recent Inventory Snapshot
                </h3>
                <Link to="/app/products" className="btn btn-ghost btn-sm">
                  <Package size={14} /> Manage All
                </Link>
              </div>
              <div className="table-wrap">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>SKU</th>
                      <th>Product</th>
                      <th>Qty</th>
                      <th>Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {products.slice(0, 5).map((p) => (
                      <tr key={p.id}>
                        <td className="font-mono" style={{ color: "#22d3ee", fontSize: "0.8rem" }}>
                          {p.sku}
                        </td>
                        <td>{p.name}</td>
                        <td>{p.quantity}</td>
                        <td>
                          {p.quantity === 0 ? (
                            <span className="badge badge-danger">Out</span>
                          ) : p.is_low_stock ? (
                            <span className="badge badge-warn">Low</span>
                          ) : (
                            <span className="badge badge-ok">Healthy</span>
                          )}
                        </td>
                      </tr>
                    ))}
                    {products.length === 0 && (
                      <tr>
                        <td colSpan={4} style={{ color: "var(--text-muted)", textAlign: "center" }}>
                          No products found.
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        </>
      )}
    </AppLayout>
  );
}
