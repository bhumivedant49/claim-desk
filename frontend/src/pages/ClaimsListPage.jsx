import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api.js";
import ErrorBanner from "../components/ErrorBanner.jsx";
import StatusBadge from "../components/StatusBadge.jsx";

const STATUSES = ["", "SUBMITTED", "APPROVED", "PAID", "REJECTED"];

function formatINR(amount) {
  return new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", minimumFractionDigits: 2 }).format(amount);
}

export default function ClaimsListPage() {
  const [claims, setClaims] = useState([]);
  const [statusFilter, setStatusFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  async function loadClaims() {
    setLoading(true);
    setError(null);
    const path = statusFilter ? `/claims?status=${statusFilter}` : "/claims";
    const { data, error: err } = await api.get(path);
    setLoading(false);
    if (err) { setError(err); return; }
    setClaims(data);
  }

  useEffect(() => { loadClaims(); }, [statusFilter]);

  return (
    <div>
      <div className="page-header">
        <h2>Expense Claims</h2>
        <div className="page-header-actions">
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="filter-select"
          >
            {STATUSES.map((s) => (
              <option key={s} value={s}>{s || "All Statuses"}</option>
            ))}
          </select>
          <Link to="/claims/new" className="btn btn-primary">+ New Claim</Link>
        </div>
      </div>

      <ErrorBanner error={error} onDismiss={() => setError(null)} />

      {loading && <p className="loading-msg">Loading claims…</p>}

      {!loading && !error && claims.length === 0 && (
        <p className="empty-msg">No claims found.</p>
      )}

      {!loading && claims.length > 0 && (
        <table className="claims-table">
          <thead>
            <tr>
              <th>Ref</th>
              <th>Owner</th>
              <th>Category</th>
              <th>Merchant</th>
              <th>Amount</th>
              <th>Date</th>
              <th>Status</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {claims.map((c) => (
              <tr key={c.id}>
                <td><code>{c.display_ref}</code></td>
                <td>{c.owner_name}</td>
                <td>{c.category.replace("_", " ")}</td>
                <td>{c.merchant}</td>
                <td>{formatINR(c.amount)}</td>
                <td>{c.expense_date}</td>
                <td><StatusBadge status={c.status} /></td>
                <td>
                  <Link to={`/claims/${c.id}`} className="btn btn-sm btn-outline">View</Link>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
