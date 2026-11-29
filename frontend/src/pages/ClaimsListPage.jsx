import { useEffect, useState, useCallback } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { api } from "../api.js";
import ErrorBanner from "../components/ErrorBanner.jsx";
import StatusBadge from "../components/StatusBadge.jsx";
import SummaryCards from "../components/SummaryCards.jsx";

function formatINR(amount) {
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    minimumFractionDigits: 2,
  }).format(amount);
}

export default function ClaimsListPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const selectedStatus = searchParams.get("status") || "";

  const [claims, setClaims] = useState([]);
  const [claimsLoading, setClaimsLoading] = useState(true);
  const [claimsError, setClaimsError] = useState(null);

  const [summary, setSummary] = useState(null);
  const [summaryLoading, setSummaryLoading] = useState(true);
  const [summaryError, setSummaryError] = useState(null);

  const user = JSON.parse(sessionStorage.getItem("user") || "null");
  const isAdmin = user?.role === "ADMIN";

  const loadSummary = useCallback(async () => {
    setSummaryLoading(true);
    setSummaryError(null);
    const { data, error: err } = await api.get("/claims/summary");
    setSummaryLoading(false);
    if (err) {
      setSummaryError(err);
      return;
    }
    setSummary(data);
  }, []);

  const loadClaims = useCallback(async () => {
    setClaimsLoading(true);
    setClaimsError(null);
    const path = selectedStatus ? `/claims?status=${selectedStatus}` : "/claims";
    const { data, error: err } = await api.get(path);
    setClaimsLoading(false);
    if (err) {
      setClaimsError(err);
      return;
    }
    setClaims(data);
  }, [selectedStatus]);

  useEffect(() => {
    loadSummary();
  }, [loadSummary]);

  useEffect(() => {
    loadClaims();
  }, [loadClaims]);

  function handleSelectStatus(statusValue) {
    if (statusValue) {
      setSearchParams({ status: statusValue });
    } else {
      setSearchParams({});
    }
  }

  return (
    <div className="claims-list-page">
      <div className="page-header">
        <h2>Expense Claims</h2>
        <div className="page-header-actions">
          {!isAdmin && (
            <Link to="/claims/new" className="btn btn-primary">
              + New Claim
            </Link>
          )}
        </div>
      </div>

      {/* Summary Error Banner (if summary request fails, table still renders) */}
      <ErrorBanner error={summaryError} onDismiss={() => setSummaryError(null)} />

      {/* Top Stat Summary Cards Row (5 Cards) */}
      <SummaryCards
        summary={summary}
        selectedStatus={selectedStatus}
        onSelectStatus={handleSelectStatus}
        loading={summaryLoading}
      />

      {/* Claims Error Banner */}
      <ErrorBanner error={claimsError} onDismiss={() => setClaimsError(null)} />

      {claimsLoading && <p className="loading-msg">Loading claims…</p>}

      {!claimsLoading && !claimsError && claims.length === 0 && (
        <p className="empty-msg">
          {selectedStatus
            ? `No ${selectedStatus.toLowerCase()} claims found.`
            : "No claims found."}
        </p>
      )}

      {!claimsLoading && claims.length > 0 && (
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
                  <Link to={`/claims/${c.id}`} className="btn btn-sm btn-outline">
                    View
                  </Link>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
