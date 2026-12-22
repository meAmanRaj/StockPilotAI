import React, { useEffect, useState } from "react";
import { ArrowUpDown, Edit2, Plus, Search, Trash2 } from "lucide-react";
import { apiClient, ApiClientError } from "../api/client";
import { AppLayout } from "../components/AppLayout";
import { useAuth } from "../context/AuthContext";
import type { Product, Supplier } from "../types/api";

export function ProductsPage() {
  const { token, isAdmin } = useAuth();
  const [products, setProducts] = useState<Product[]>([]);
  const [suppliers, setSuppliers] = useState<Supplier[]>([]);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [total, setTotal] = useState(0);
  const [search, setSearch] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("");
  const [lowStockOnly, setLowStockOnly] = useState(false);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Create / Edit Modal
  const [showFormModal, setShowFormModal] = useState(false);
  const [editing, setEditing] = useState<Product | null>(null);
  const [sku, setSku] = useState("");
  const [name, setName] = useState("");
  const [category, setCategory] = useState("");
  const [description, setDescription] = useState("");
  const [quantity, setQuantity] = useState("0");
  const [unitPrice, setUnitPrice] = useState("0.00");
  const [reorderThreshold, setReorderThreshold] = useState("10");
  const [targetStock, setTargetStock] = useState("30");
  const [defaultSupplierId, setDefaultSupplierId] = useState<string>("");
  const [saving, setSaving] = useState(false);

  // Stock Adjust Modal
  const [adjustTarget, setAdjustTarget] = useState<Product | null>(null);
  const [delta, setDelta] = useState("1");
  const [reason, setReason] = useState("");

  const loadProducts = async () => {
    if (!token) return;
    setLoading(true);
    setError(null);
    try {
      const [prodRes, supRes] = await Promise.all([
        apiClient.listProducts(token, {
          page,
          pageSize: 8,
          search,
          category: categoryFilter,
          lowStockOnly,
        }),
        apiClient.listSuppliers(token, 1, 100),
      ]);
      setProducts(prodRes.items);
      setTotalPages(Math.max(1, prodRes.total_pages));
      setTotal(prodRes.total);
      setSuppliers(supRes.items);
    } catch (err) {
      setError(err instanceof ApiClientError ? err.message : "Failed to load products.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadProducts();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token, page, lowStockOnly]);

  const openCreateModal = () => {
    setEditing(null);
    setSku("");
    setName("");
    setCategory("");
    setDescription("");
    setQuantity("0");
    setUnitPrice("0.00");
    setReorderThreshold("10");
    setTargetStock("30");
    setDefaultSupplierId("");
    setShowFormModal(true);
  };

  const openEditModal = (p: Product) => {
    setEditing(p);
    setSku(p.sku);
    setName(p.name);
    setCategory(p.category);
    setDescription(p.description ?? "");
    setQuantity(String(p.quantity));
    setUnitPrice(p.unit_price);
    setReorderThreshold(String(p.reorder_threshold));
    setTargetStock(String(p.target_stock_level));
    setDefaultSupplierId(p.default_supplier_id ? String(p.default_supplier_id) : "");
    setShowFormModal(true);
  };

  const handleSaveProduct = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!token) return;
    setSaving(true);
    setError(null);
    try {
      const supplierIdNum = defaultSupplierId ? Number(defaultSupplierId) : null;
      if (editing) {
        await apiClient.updateProduct(token, editing.id, {
          sku,
          name,
          category,
          description: description || null,
          unit_price: Number(unitPrice),
          reorder_threshold: Number(reorderThreshold),
          target_stock_level: Number(targetStock),
          default_supplier_id: supplierIdNum,
        });
      } else {
        await apiClient.createProduct(token, {
          sku,
          name,
          category,
          description: description || null,
          quantity: Number(quantity),
          unit_price: Number(unitPrice),
          reorder_threshold: Number(reorderThreshold),
          target_stock_level: Number(targetStock),
          default_supplier_id: supplierIdNum,
        });
      }
      setShowFormModal(false);
      await loadProducts();
    } catch (err) {
      setError(err instanceof ApiClientError ? err.message : "Failed to save product.");
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (product: Product) => {
    if (!token || !isAdmin) return;
    setError(null);
    try {
      await apiClient.deleteProduct(token, product.id);
      await loadProducts();
    } catch (err) {
      setError(err instanceof ApiClientError ? err.message : "Failed to delete product.");
    }
  };

  const handleAdjustStock = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!token || !adjustTarget) return;
    setSaving(true);
    setError(null);
    try {
      await apiClient.adjustStock(token, adjustTarget.id, {
        delta: Number(delta),
        reason,
      });
      setAdjustTarget(null);
      setReason("");
      await loadProducts();
    } catch (err) {
      setError(err instanceof ApiClientError ? err.message : "Failed to adjust stock.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <AppLayout
      title="Products & Inventory"
      subtitle="Create, edit, search, paginate, and atomically adjust SKU stock levels"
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
        <form
          onSubmit={(e) => {
            e.preventDefault();
            setPage(1);
            loadProducts();
          }}
          style={{ display: "flex", flexWrap: "wrap", gap: "10px", flex: 1, minWidth: "240px" }}
        >
          <div style={{ position: "relative", flex: "1 1 200px" }}>
            <input
              className="input"
              placeholder="Search SKU or product name..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          <input
            className="input"
            style={{ flex: "0 1 160px" }}
            placeholder="Category filter..."
            value={categoryFilter}
            onChange={(e) => setCategoryFilter(e.target.value)}
          />
          <label
            style={{
              display: "inline-flex",
              alignItems: "center",
              gap: "6px",
              fontSize: "0.85rem",
              color: "var(--text-secondary)",
              cursor: "pointer",
            }}
          >
            <input
              type="checkbox"
              checked={lowStockOnly}
              onChange={(e) => {
                setPage(1);
                setLowStockOnly(e.target.checked);
              }}
            />
            Low Stock Only
          </label>
          <button type="submit" className="btn btn-ghost">
            <Search size={15} /> Filter
          </button>
        </form>

        <button type="button" className="btn btn-primary" onClick={openCreateModal}>
          <Plus size={16} /> Add Product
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
                  <th>SKU</th>
                  <th>Name</th>
                  <th>Category</th>
                  <th>Qty</th>
                  <th>Reorder At</th>
                  <th>Unit Price</th>
                  <th>Status</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {products.map((p) => (
                  <tr key={p.id}>
                    <td className="font-mono" style={{ color: "#22d3ee", fontSize: "0.8rem" }}>
                      {p.sku}
                    </td>
                    <td style={{ fontWeight: 600 }}>{p.name}</td>
                    <td>{p.category}</td>
                    <td>{p.quantity}</td>
                    <td>{p.reorder_threshold}</td>
                    <td>${p.unit_price}</td>
                    <td>
                      {p.quantity === 0 ? (
                        <span className="badge badge-danger">Out of Stock</span>
                      ) : p.is_low_stock ? (
                        <span className="badge badge-warn">Low Stock</span>
                      ) : (
                        <span className="badge badge-ok">Healthy</span>
                      )}
                    </td>
                    <td>
                      <div style={{ display: "flex", gap: "6px" }}>
                        <button
                          type="button"
                          className="btn btn-ghost btn-sm"
                          onClick={() => {
                            setAdjustTarget(p);
                            setDelta("5");
                            setReason("");
                          }}
                          title="Adjust Stock"
                        >
                          <ArrowUpDown size={14} /> Stock
                        </button>
                        <button
                          type="button"
                          className="btn btn-ghost btn-sm"
                          onClick={() => openEditModal(p)}
                          aria-label={`Edit ${p.sku}`}
                        >
                          <Edit2 size={14} />
                        </button>
                        {isAdmin && (
                          <button
                            type="button"
                            className="btn btn-danger btn-sm"
                            onClick={() => handleDelete(p)}
                            aria-label={`Delete ${p.sku}`}
                          >
                            <Trash2 size={14} />
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
                {products.length === 0 && (
                  <tr>
                    <td colSpan={8} style={{ textAlign: "center", color: "var(--text-muted)", padding: "28px" }}>
                      No products matched your filters.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        )}

        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            padding: "14px 18px 8px",
            fontSize: "0.84rem",
            color: "var(--text-secondary)",
          }}
        >
          <span>
            Showing page {page} of {totalPages} ({total} total SKUs)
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

      {/* Create / Edit Modal */}
      {showFormModal && (
        <div className="modal-backdrop">
          <div className="glass-card modal-panel">
            <h2 className="font-display" style={{ margin: "0 0 16px" }}>
              {editing ? `Edit ${editing.sku}` : "Create New Product"}
            </h2>
            <form onSubmit={handleSaveProduct} style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
              <div className="two-col-grid">
                <div>
                  <label className="field-label">SKU (Alphanumeric, - or _)</label>
                  <input className="input" value={sku} onChange={(e) => setSku(e.target.value)} required />
                </div>
                <div>
                  <label className="field-label">Category</label>
                  <input className="input" value={category} onChange={(e) => setCategory(e.target.value)} required />
                </div>
              </div>
              <div>
                <label className="field-label">Product Name</label>
                <input className="input" value={name} onChange={(e) => setName(e.target.value)} required />
              </div>
              <div>
                <label className="field-label">Description</label>
                <input className="input" value={description} onChange={(e) => setDescription(e.target.value)} />
              </div>
              <div className="two-col-grid">
                {!editing && (
                  <div>
                    <label className="field-label">Initial Quantity</label>
                    <input
                      type="number"
                      min={0}
                      className="input"
                      value={quantity}
                      onChange={(e) => setQuantity(e.target.value)}
                      required
                    />
                  </div>
                )}
                <div>
                  <label className="field-label">Unit Price ($)</label>
                  <input
                    type="number"
                    step="0.01"
                    min={0}
                    className="input"
                    value={unitPrice}
                    onChange={(e) => setUnitPrice(e.target.value)}
                    required
                  />
                </div>
                <div>
                  <label className="field-label">Reorder Threshold</label>
                  <input
                    type="number"
                    min={0}
                    className="input"
                    value={reorderThreshold}
                    onChange={(e) => setReorderThreshold(e.target.value)}
                    required
                  />
                </div>
                <div>
                  <label className="field-label">Target Stock Level</label>
                  <input
                    type="number"
                    min={1}
                    className="input"
                    value={targetStock}
                    onChange={(e) => setTargetStock(e.target.value)}
                    required
                  />
                </div>
              </div>
              <div>
                <label className="field-label">Default Supplier (Optional)</label>
                <select
                  className="select"
                  value={defaultSupplierId}
                  onChange={(e) => setDefaultSupplierId(e.target.value)}
                >
                  <option value="">None</option>
                  {suppliers.map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.name}
                    </option>
                  ))}
                </select>
              </div>
              <div style={{ display: "flex", justifyContent: "flex-end", gap: "10px", marginTop: "8px" }}>
                <button type="button" className="btn btn-ghost" onClick={() => setShowFormModal(false)}>
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary" disabled={saving}>
                  {saving ? "Saving..." : editing ? "Save Changes" : "Create Product"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Atomic Stock Adjustment Modal */}
      {adjustTarget && (
        <div className="modal-backdrop">
          <div className="glass-card modal-panel">
            <h2 className="font-display" style={{ margin: "0 0 8px" }}>
              Adjust Stock: {adjustTarget.sku}
            </h2>
            <p style={{ margin: "0 0 16px", fontSize: "0.85rem", color: "var(--text-secondary)" }}>
              Current on-hand quantity: <strong>{adjustTarget.quantity}</strong>. Executed atomically via
              PostgreSQL row lock.
            </p>
            <form onSubmit={handleAdjustStock} style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
              <div>
                <label className="field-label">Delta (positive to add, negative to deduct)</label>
                <input
                  type="number"
                  className="input"
                  value={delta}
                  onChange={(e) => setDelta(e.target.value)}
                  required
                />
              </div>
              <div>
                <label className="field-label">Reason</label>
                <input
                  className="input"
                  placeholder="e.g. Cycle count correction or order fulfillment"
                  value={reason}
                  onChange={(e) => setReason(e.target.value)}
                  required
                  minLength={2}
                />
              </div>
              <div style={{ display: "flex", justifyContent: "flex-end", gap: "10px", marginTop: "8px" }}>
                <button type="button" className="btn btn-ghost" onClick={() => setAdjustTarget(null)}>
                  Cancel
                </button>
                <button type="submit" className="btn btn-cyan" disabled={saving}>
                  {saving ? "Updating..." : "Apply Stock Change"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </AppLayout>
  );
}
