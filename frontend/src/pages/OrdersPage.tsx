import React, { useEffect, useState } from "react";
import { Check, PackageCheck, Plus, X } from "lucide-react";
import { apiClient, ApiClientError } from "../api/client";
import { AppLayout } from "../components/AppLayout";
import { useAuth } from "../context/AuthContext";
import type { Product, PurchaseOrder, PurchaseOrderStatus, Supplier } from "../types/api";

function statusBadge(status: PurchaseOrderStatus): string {
  switch (status) {
    case "pending_approval":
      return "badge badge-warn";
    case "approved":
      return "badge badge-cyan";
    case "received":
      return "badge badge-ok";
    case "rejected":
    case "cancelled":
      return "badge badge-danger";
  }
}

export function OrdersPage() {
  const { token, isAdmin } = useAuth();
  const [orders, setOrders] = useState<PurchaseOrder[]>([]);
  const [suppliers, setSuppliers] = useState<Supplier[]>([]);
  const [products, setProducts] = useState<Product[]>([]);
  const [statusFilter, setStatusFilter] = useState<PurchaseOrderStatus | "">("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Create modal
  const [showCreate, setShowCreate] = useState(false);
  const [supplierId, setSupplierId] = useState("");
  const [productId, setProductId] = useState("");
  const [qtyOrdered, setQtyOrdered] = useState("10");
  const [notes, setNotes] = useState("");
  const [saving, setSaving] = useState(false);

  const loadOrders = async () => {
    if (!token) return;
    setLoading(true);
    setError(null);
    try {
      const [ordRes, supRes, prodRes] = await Promise.all([
        apiClient.listOrders(token, { page: 1, pageSize: 30, status: statusFilter }),
        apiClient.listSuppliers(token, 1, 100),
        apiClient.listProducts(token, { page: 1, pageSize: 100 }),
      ]);
      setOrders(ordRes.items);
      setSuppliers(supRes.items);
      setProducts(prodRes.items);
      if (!supplierId && supRes.items[0]) setSupplierId(String(supRes.items[0].id));
      if (!productId && prodRes.items[0]) setProductId(String(prodRes.items[0].id));
    } catch (err) {
      setError(err instanceof ApiClientError ? err.message : "Failed to load purchase orders.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadOrders();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token, statusFilter]);

  const supplierName = (id: number) => suppliers.find((s) => s.id === id)?.name ?? `Supplier #${id}`;

  const handleCreateOrder = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!token || !supplierId || !productId) return;
    setSaving(true);
    setError(null);
    try {
      await apiClient.createOrder(token, {
        supplier_id: Number(supplierId),
        notes: notes || null,
        items: [{ product_id: Number(productId), quantity_ordered: Number(qtyOrdered) }],
      });
      setShowCreate(false);
      setNotes("");
      await loadOrders();
    } catch (err) {
      setError(err instanceof ApiClientError ? err.message : "Failed to create purchase request.");
    } finally {
      setSaving(false);
    }
  };

  const handleAction = async (orderId: number, action: "approve" | "reject" | "receive") => {
    if (!token) return;
    setError(null);
    try {
      if (action === "approve") await apiClient.approveOrder(token, orderId);
      if (action === "reject") await apiClient.rejectOrder(token, orderId);
      if (action === "receive") await apiClient.receiveOrder(token, orderId);
      await loadOrders();
    } catch (err) {
      setError(err instanceof ApiClientError ? err.message : `Order ${action} failed.`);
    }
  };

  return (
    <AppLayout
      title="Purchase Orders"
      subtitle="Create purchase requests, enforce admin approvals, and atomically receive stock"
    >
      {error && (
        <div className="alert-banner alert-error">
          <span>{error}</span>
          <button type="button" className="btn btn-ghost btn-sm" onClick={() => setError(null)}>
            Dismiss
          </button>
        </div>
      )}

      <div
        className="glass-card"
        style={{
          padding: "16px",
          display: "flex",
          flexWrap: "wrap",
          gap: "12px",
          alignItems: "center",
          justifyContent: "space-between",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
          <span style={{ fontSize: "0.85rem", color: "var(--text-secondary)" }}>Status:</span>
          <select
            className="select"
            style={{ width: "200px" }}
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value as PurchaseOrderStatus | "")}
          >
            <option value="">All Statuses</option>
            <option value="pending_approval">Pending Approval</option>
            <option value="approved">Approved</option>
            <option value="received">Received</option>
            <option value="rejected">Rejected</option>
          </select>
        </div>

        <button
          type="button"
          className="btn btn-primary"
          onClick={() => setShowCreate(true)}
          disabled={suppliers.length === 0 || products.length === 0}
        >
          <Plus size={16} /> New Purchase Request
        </button>
      </div>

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
                  <th>Order #</th>
                  <th>Supplier</th>
                  <th>Items</th>
                  <th>Total</th>
                  <th>Status</th>
                  <th>Workflow Actions</th>
                </tr>
              </thead>
              <tbody>
                {orders.map((o) => (
                  <tr key={o.id}>
                    <td className="font-mono" style={{ color: "#22d3ee", fontSize: "0.82rem" }}>
                      {o.order_number}
                    </td>
                    <td>{supplierName(o.supplier_id)}</td>
                    <td>{o.items.length} line(s)</td>
                    <td>${o.total_amount}</td>
                    <td>
                      <span className={statusBadge(o.status)}>{o.status.replace("_", " ")}</span>
                    </td>
                    <td>
                      <div style={{ display: "flex", gap: "6px", flexWrap: "wrap" }}>
                        {o.status === "pending_approval" && isAdmin && (
                          <>
                            <button
                              type="button"
                              className="btn btn-cyan btn-sm"
                              onClick={() => handleAction(o.id, "approve")}
                            >
                              <Check size={14} /> Approve
                            </button>
                            <button
                              type="button"
                              className="btn btn-danger btn-sm"
                              onClick={() => handleAction(o.id, "reject")}
                            >
                              <X size={14} /> Reject
                            </button>
                          </>
                        )}
                        {o.status === "approved" && (
                          <button
                            type="button"
                            className="btn btn-primary btn-sm"
                            onClick={() => handleAction(o.id, "receive")}
                          >
                            <PackageCheck size={14} /> Receive Stock
                          </button>
                        )}
                        {o.status === "pending_approval" && !isAdmin && (
                          <span style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>
                            Awaiting Admin
                          </span>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
                {orders.length === 0 && (
                  <tr>
                    <td colSpan={6} style={{ textAlign: "center", color: "var(--text-muted)", padding: "28px" }}>
                      No purchase orders found.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {showCreate && (
        <div className="modal-backdrop">
          <div className="glass-card modal-panel">
            <h2 className="font-display" style={{ margin: "0 0 16px" }}>
              Create Purchase Request
            </h2>
            <form onSubmit={handleCreateOrder} style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
              <div>
                <label className="field-label">Supplier</label>
                <select className="select" value={supplierId} onChange={(e) => setSupplierId(e.target.value)} required>
                  {suppliers.map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.name}
                    </option>
                  ))}
                </select>
              </div>
              <div className="two-col-grid">
                <div>
                  <label className="field-label">Product SKU</label>
                  <select className="select" value={productId} onChange={(e) => setProductId(e.target.value)} required>
                    {products.map((p) => (
                      <option key={p.id} value={p.id}>
                        {p.sku} — {p.name} (Qty: {p.quantity})
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="field-label">Quantity Ordered</label>
                  <input
                    type="number"
                    min={1}
                    className="input"
                    value={qtyOrdered}
                    onChange={(e) => setQtyOrdered(e.target.value)}
                    required
                  />
                </div>
              </div>
              <div>
                <label className="field-label">Notes</label>
                <input
                  className="input"
                  placeholder="Optional replenishment notes"
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                />
              </div>
              <div style={{ display: "flex", justifyContent: "flex-end", gap: "10px", marginTop: "8px" }}>
                <button type="button" className="btn btn-ghost" onClick={() => setShowCreate(false)}>
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary" disabled={saving}>
                  {saving ? "Submitting..." : "Submit Request"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </AppLayout>
  );
}
