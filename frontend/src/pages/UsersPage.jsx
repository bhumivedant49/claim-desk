import { useState, useEffect } from "react";
import { Link, Navigate } from "react-router-dom";
import { api } from "../api.js";
import ErrorBanner from "../components/ErrorBanner.jsx";

export default function UsersPage() {
  const currentUser = JSON.parse(sessionStorage.getItem("user") || "null");

  // Non-admin navigating directly is blocked
  if (!currentUser || currentUser.role !== "ADMIN") {
    return (
      <div className="container" style={{ padding: "2rem 1rem" }}>
        <div className="card" style={{ padding: "2rem", textAlign: "center" }}>
          <h2>Access Denied</h2>
          <p style={{ color: "var(--color-text-muted)", marginTop: "0.5rem" }}>
            You aren't allowed to do that. Only administrators can access user management.
          </p>
          <div style={{ marginTop: "1.5rem" }}>
            <Link to="/" className="btn btn-primary">Return to Claims</Link>
          </div>
        </div>
      </div>
    );
  }

  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [successMsg, setSuccessMsg] = useState("");

  // Form state
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState("EMPLOYEE");
  const [managerId, setManagerId] = useState("");
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    loadUsers();
  }, []);

  async function loadUsers() {
    setLoading(true);
    setError(null);
    const { data, error: err } = await api.get("/users");
    if (err) {
      setError(err);
    } else {
      setUsers(data || []);
    }
    setLoading(false);
  }

  // Filter manager choices to only MANAGER and ADMIN users
  const managerOptions = users.filter((u) => u.role === "MANAGER" || u.role === "ADMIN");

  async function handleCreateUser(e) {
    e.preventDefault();
    setError(null);
    setSuccessMsg("");

    if (!name.trim()) {
      setError({ status: 422, statusText: "Unprocessable Entity", code: "VALIDATION_ERROR", message: "Name is required." });
      return;
    }
    if (password.length < 8) {
      setError({ status: 422, statusText: "Unprocessable Entity", code: "VALIDATION_ERROR", message: "Password must be at least 8 characters long." });
      return;
    }

    setSubmitting(true);
    const payload = {
      name: name.trim(),
      email: email.trim(),
      password,
      role,
      manager_id: managerId ? parseInt(managerId, 10) : null,
    };

    const { data, error: err } = await api.post("/users", payload);
    setSubmitting(false);

    if (err) {
      setError(err);
    } else {
      setSuccessMsg(`User "${data.name}" (${data.email}) created successfully.`);
      setName("");
      setEmail("");
      setPassword("");
      setRole("EMPLOYEE");
      setManagerId("");
      loadUsers();
    }
  }

  return (
    <div className="container" style={{ padding: "2rem 1rem", maxWidth: "980px" }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "1.5rem" }}>
        <div>
          <h1 style={{ margin: 0, fontSize: "1.75rem" }}>User Management</h1>
          <p style={{ margin: "0.25rem 0 0", color: "var(--color-text-muted)", fontSize: "0.9rem" }}>
            Admin-only provisioning and user directory
          </p>
        </div>
        <Link to="/" className="btn btn-secondary">
          &larr; Back to Claims
        </Link>
      </div>

      <ErrorBanner error={error} onDismiss={() => setError(null)} />

      {successMsg && (
        <div
          style={{
            background: "#dcfce7",
            color: "#15803d",
            padding: "0.75rem 1rem",
            borderRadius: "8px",
            marginBottom: "1.5rem",
            fontWeight: 600,
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
          }}
        >
          <span>✓ {successMsg}</span>
          <button
            type="button"
            onClick={() => setSuccessMsg("")}
            style={{ background: "none", border: "none", color: "#15803d", cursor: "pointer", fontWeight: "bold" }}
          >
            ✕
          </button>
        </div>
      )}

      {/* Create User Card */}
      <div className="card" style={{ padding: "1.5rem", marginBottom: "2rem" }}>
        <h2 style={{ marginTop: 0, fontSize: "1.2rem", marginBottom: "1rem" }}>Create New User</h2>
        <form onSubmit={handleCreateUser} style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))", gap: "1rem" }}>
          <div>
            <label style={{ display: "block", fontSize: "0.82rem", fontWeight: 600, marginBottom: "0.35rem" }}>
              Full Name *
            </label>
            <input
              type="text"
              className="input-field"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g. John Doe"
              required
            />
          </div>

          <div>
            <label style={{ display: "block", fontSize: "0.82rem", fontWeight: 600, marginBottom: "0.35rem" }}>
              Email Address *
            </label>
            <input
              type="email"
              className="input-field"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="e.g. john@claimdesk.test"
              required
            />
          </div>

          <div>
            <label style={{ display: "block", fontSize: "0.82rem", fontWeight: 600, marginBottom: "0.35rem" }}>
              Password (min 8 chars) *
            </label>
            <input
              type="password"
              className="input-field"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="At least 8 characters"
              minLength={8}
              required
            />
          </div>

          <div>
            <label style={{ display: "block", fontSize: "0.82rem", fontWeight: 600, marginBottom: "0.35rem" }}>
              Role *
            </label>
            <select
              className="input-field"
              value={role}
              onChange={(e) => setRole(e.target.value)}
            >
              <option value="EMPLOYEE">EMPLOYEE</option>
              <option value="MANAGER">MANAGER</option>
              <option value="FINANCE">FINANCE</option>
            </select>
          </div>

          <div>
            <label style={{ display: "block", fontSize: "0.82rem", fontWeight: 600, marginBottom: "0.35rem" }}>
              Reporting Manager
            </label>
            <select
              className="input-field"
              value={managerId}
              onChange={(e) => setManagerId(e.target.value)}
            >
              <option value="">Default (Admin: {currentUser.name})</option>
              {managerOptions.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.name} ({m.role})
                </option>
              ))}
            </select>
          </div>

          <div style={{ display: "flex", alignItems: "flex-end" }}>
            <button
              type="submit"
              className="btn btn-primary"
              disabled={submitting}
              style={{ width: "100%", padding: "0.65rem 1rem" }}
            >
              {submitting ? "Creating..." : "+ Create User"}
            </button>
          </div>
        </form>
      </div>

      {/* User Directory Table */}
      <div className="card" style={{ padding: "1.5rem" }}>
        <h2 style={{ marginTop: 0, fontSize: "1.2rem", marginBottom: "1rem" }}>
          User Directory ({users.length})
        </h2>
        {loading ? (
          <p style={{ color: "var(--color-text-muted)" }}>Loading users...</p>
        ) : (
          <div style={{ overflowX: "auto" }}>
            <table className="claims-table" style={{ width: "100%", textAlign: "left" }}>
              <thead>
                <tr>
                  <th style={{ width: "60px" }}>ID</th>
                  <th>Name</th>
                  <th>Email</th>
                  <th>Role</th>
                  <th>Manager</th>
                </tr>
              </thead>
              <tbody>
                {users.map((u) => {
                  const mgr = users.find((m) => m.id === u.manager_id);
                  return (
                    <tr key={u.id}>
                      <td style={{ color: "var(--color-text-muted)", fontSize: "0.85rem" }}>#{u.id}</td>
                      <td style={{ fontWeight: 600 }}>{u.name}</td>
                      <td>{u.email}</td>
                      <td>
                        <span className="role-badge">{u.role}</span>
                      </td>
                      <td style={{ fontSize: "0.88rem", color: mgr ? "var(--color-text)" : "var(--color-text-muted)" }}>
                        {mgr ? `${mgr.name} (#${mgr.id})` : "None (Reports to Admin)"}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
