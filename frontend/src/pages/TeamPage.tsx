import React, { useEffect, useState } from "react";
import { UserPlus } from "lucide-react";
import { apiClient, ApiClientError } from "../api/client";
import { AppLayout } from "../components/AppLayout";
import { useAuth } from "../context/AuthContext";
import type { UserResponse, UserRole } from "../types/api";

export function TeamPage() {
  const { token, isAdmin } = useAuth();
  const [users, setUsers] = useState<UserResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState<UserRole>("employee");
  const [saving, setSaving] = useState(false);

  const loadUsers = async () => {
    if (!token || !isAdmin) return;
    setLoading(true);
    setError(null);
    try {
      const res = await apiClient.listUsers(token, 1, 50);
      setUsers(res.items);
    } catch (err) {
      setError(err instanceof ApiClientError ? err.message : "Failed to load team members.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadUsers();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token, isAdmin]);

  const handleCreateUser = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!token) return;
    setSaving(true);
    setError(null);
    try {
      await apiClient.createUser(token, { full_name: fullName, email, password, role });
      setFullName("");
      setEmail("");
      setPassword("");
      await loadUsers();
    } catch (err) {
      setError(err instanceof ApiClientError ? err.message : "Failed to add user.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <AppLayout title="Team & Roles" subtitle="Admin-only workspace user provisioning">
      {error && (
        <div className="alert-banner alert-error">
          <span>{error}</span>
        </div>
      )}

      <div className="two-col-grid">
        <div className="glass-card" style={{ padding: "20px" }}>
          <h3 className="font-display" style={{ margin: "0 0 14px" }}>
            Add Workspace Member
          </h3>
          <form onSubmit={handleCreateUser} style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
            <div>
              <label className="field-label">Full Name</label>
              <input className="input" value={fullName} onChange={(e) => setFullName(e.target.value)} required minLength={2} />
            </div>
            <div>
              <label className="field-label">Email</label>
              <input type="email" className="input" value={email} onChange={(e) => setEmail(e.target.value)} required />
            </div>
            <div>
              <label className="field-label">Temporary Password</label>
              <input type="password" className="input" value={password} onChange={(e) => setPassword(e.target.value)} required minLength={8} />
            </div>
            <div>
              <label className="field-label">Role</label>
              <select className="select" value={role} onChange={(e) => setRole(e.target.value as UserRole)}>
                <option value="employee">Employee</option>
                <option value="admin">Admin</option>
              </select>
            </div>
            <button type="submit" className="btn btn-primary" disabled={saving}>
              <UserPlus size={16} /> {saving ? "Creating..." : "Add Member"}
            </button>
          </form>
        </div>

        <div className="glass-card" style={{ padding: "20px" }}>
          <h3 className="font-display" style={{ margin: "0 0 14px" }}>
            Workspace Members ({users.length})
          </h3>
          {loading ? (
            <div style={{ padding: "30px", display: "grid", placeItems: "center" }}>
              <div className="spinner" />
            </div>
          ) : (
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Name</th>
                    <th>Email</th>
                    <th>Role</th>
                  </tr>
                </thead>
                <tbody>
                  {users.map((u) => (
                    <tr key={u.id}>
                      <td style={{ fontWeight: 600 }}>{u.full_name}</td>
                      <td>{u.email}</td>
                      <td>
                        <span className={u.role === "admin" ? "badge badge-violet" : "badge badge-cyan"}>
                          {u.role}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </AppLayout>
  );
}
