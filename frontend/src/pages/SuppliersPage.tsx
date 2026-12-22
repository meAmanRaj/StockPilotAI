import React, { useEffect, useState } from "react";
import { Edit2, Plus, Trash2 } from "lucide-react";
import { apiClient, ApiClientError } from "../api/client";
import { AppLayout } from "../components/AppLayout";
import { useAuth } from "../context/AuthContext";
import type { Supplier } from "../types/api";

export function SuppliersPage() {
  const { token, isAdmin } = useAuth();
  const [suppliers, setSuppliers] = useState<Supplier[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [showModal, setShowModal] = useState(false);
  const [editing, setEditing] = useState<Supplier | null>(null);
  const [name, setName] = useState("");
  const [contactName, setContactName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [address, setAddress] = useState("");
  const [leadTimeDays, setLeadTimeDays] = useState("3");
  const [isActive, setIsActive] = useState(true);
  const [saving, setSaving] = useState(false);

  const loadSuppliers = async () => {
    if (!token) return;
    setLoading(true);
    setError(null);
    try {
      const res = await apiClient.listSuppliers(token, 1, 50);
      setSuppliers(res.items);
    } catch (err) {
      setError(err instanceof ApiClientError ? err.message : "Failed to load suppliers.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadSuppliers();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token]);

  const openCreate = () => {
    setEditing(null);
    setName("");
    setContactName("");
    setEmail("");
    setPhone("");
    setAddress("");
    setLeadTimeDays("3");
    setIsActive(true);
    setShowModal(true);
  };

  const openEdit = (s: Supplier) => {
    setEditing(s);
    setName(s.name);
    setContactName(s.contact_name ?? "");
    setEmail(s.email ?? "");
    setPhone(s.phone ?? "");
    setAddress(s.address ?? "");
    setLeadTimeDays(String(s.lead_time_days));
    setIsActive(s.is_active);
    setShowModal(true);
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!token) return;
    setSaving(true);
    setError(null);
    try {
      const payload = {
        name,
        contact_name: contactName || null,
        email: email || null,
        phone: phone || null,
        address: address || null,
        lead_time_days: Number(leadTimeDays),
        is_active: isActive,
      };
      if (editing) {
        await apiClient.updateSupplier(token, editing.id, payload);
      } else {
        await apiClient.createSupplier(token, payload);
      }
      setShowModal(false);
      await loadSuppliers();
    } catch (err) {
      setError(err instanceof ApiClientError ? err.message : "Failed to save supplier.");
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (supplier: Supplier) => {
    if (!token || !isAdmin) return;
    setError(null);
    try {
      await apiClient.deleteSupplier(token, supplier.id);
      await loadSuppliers();
    } catch (err) {
      setError(err instanceof ApiClientError ? err.message : "Failed to delete supplier.");
    }
  };

  return (
    <AppLayout title="Suppliers" subtitle="Manage approved vendors and lead times">
      {error && (
        <div className="alert-banner alert-error">
          <span>{error}</span>
          <button type="button" className="btn btn-ghost btn-sm" onClick={() => setError(null)}>
            Dismiss
          </button>
        </div>
      )}

      <div style={{ display: "flex", justifyContent: "flex-end" }}>
        <button type="button" className="btn btn-primary" onClick={openCreate}>
          <Plus size={16} /> Add Supplier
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
                  <th>Vendor Name</th>
                  <th>Contact</th>
                  <th>Email</th>
                  <th>Lead Time</th>
                  <th>Status</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {suppliers.map((s) => (
                  <tr key={s.id}>
                    <td style={{ fontWeight: 600 }}>{s.name}</td>
                    <td>{s.contact_name ?? "—"}</td>
                    <td>{s.email ?? "—"}</td>
                    <td>{s.lead_time_days} days</td>
                    <td>
                      <span className={s.is_active ? "badge badge-ok" : "badge badge-warn"}>
                        {s.is_active ? "Active" : "Inactive"}
                      </span>
                    </td>
                    <td>
                      <div style={{ display: "flex", gap: "6px" }}>
                        <button type="button" className="btn btn-ghost btn-sm" onClick={() => openEdit(s)}>
                          <Edit2 size={14} />
                        </button>
                        {isAdmin && (
                          <button
                            type="button"
                            className="btn btn-danger btn-sm"
                            onClick={() => handleDelete(s)}
                            aria-label={`Delete ${s.name}`}
                          >
                            <Trash2 size={14} />
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
                {suppliers.length === 0 && (
                  <tr>
                    <td colSpan={6} style={{ textAlign: "center", color: "var(--text-muted)", padding: "28px" }}>
                      No suppliers yet. Add your first vendor.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {showModal && (
        <div className="modal-backdrop">
          <div className="glass-card modal-panel">
            <h2 className="font-display" style={{ margin: "0 0 16px" }}>
              {editing ? `Edit ${editing.name}` : "Add Supplier"}
            </h2>
            <form onSubmit={handleSave} style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
              <div>
                <label className="field-label">Company Name</label>
                <input className="input" value={name} onChange={(e) => setName(e.target.value)} required minLength={2} />
              </div>
              <div className="two-col-grid">
                <div>
                  <label className="field-label">Contact Name</label>
                  <input className="input" value={contactName} onChange={(e) => setContactName(e.target.value)} />
                </div>
                <div>
                  <label className="field-label">Email</label>
                  <input type="email" className="input" value={email} onChange={(e) => setEmail(e.target.value)} />
                </div>
                <div>
                  <label className="field-label">Phone</label>
                  <input className="input" value={phone} onChange={(e) => setPhone(e.target.value)} />
                </div>
                <div>
                  <label className="field-label">Lead Time (Days)</label>
                  <input
                    type="number"
                    min={0}
                    max={365}
                    className="input"
                    value={leadTimeDays}
                    onChange={(e) => setLeadTimeDays(e.target.value)}
                    required
                  />
                </div>
              </div>
              <div>
                <label className="field-label">Address</label>
                <input className="input" value={address} onChange={(e) => setAddress(e.target.value)} />
              </div>
              <label style={{ display: "inline-flex", alignItems: "center", gap: "8px", fontSize: "0.86rem" }}>
                <input type="checkbox" checked={isActive} onChange={(e) => setIsActive(e.target.checked)} />
                Active vendor
              </label>
              <div style={{ display: "flex", justifyContent: "flex-end", gap: "10px", marginTop: "8px" }}>
                <button type="button" className="btn btn-ghost" onClick={() => setShowModal(false)}>
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary" disabled={saving}>
                  {saving ? "Saving..." : "Save Supplier"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </AppLayout>
  );
}
