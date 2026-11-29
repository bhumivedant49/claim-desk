import { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { api } from "../api.js";
import ErrorBanner from "../components/ErrorBanner.jsx";
import StatusBadge from "../components/StatusBadge.jsx";
import AIReviewPanel from "../components/AIReviewPanel.jsx";

function formatINR(amount) {
  return new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", minimumFractionDigits: 2 }).format(amount);
}

export default function ClaimDetailPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [claim, setClaim] = useState(null);
  const [claimError, setClaimError] = useState(null);

  const [actionError, setActionError] = useState(null);
  const [actionLoading, setActionLoading] = useState(false);
  const [rejectReason, setRejectReason] = useState("");
  const [showRejectInput, setShowRejectInput] = useState(false);

  const [review, setReview] = useState(null);
  const [reviewLoading, setReviewLoading] = useState(false);
  const [reviewError, setReviewError] = useState(null);

  async function loadClaim() {
    const { data, error } = await api.get(`/claims/${id}`);
    if (error) { setClaimError(error); return; }
    setClaim(data);
  }

  async function loadReview() {
    const { data, error } = await api.get(`/claims/${id}/ai-review`);
    if (error && error.code !== "NOT_FOUND") setReviewError(error);
    else if (data) setReview(data);
  }

  useEffect(() => {
    loadClaim();
    loadReview();
  }, [id]);

  async function doAction(path, body) {
    setActionError(null);
    setActionLoading(true);
    const { data, error } = await api.post(`/claims/${id}/${path}`, body);
    setActionLoading(false);
    if (error) { setActionError(error); return; }
    setClaim(data);
  }

  async function handleRunReview() {
    setReviewError(null);
    setReviewLoading(true);
    const { data, error } = await api.post(`/claims/${id}/ai-review`);
    setReviewLoading(false);
    if (error) { setReviewError(error); return; }
    setReview(data);
  }

  if (claimError) {
    return (
      <div>
        <ErrorBanner error={claimError} />
        <button className="btn btn-outline" onClick={() => navigate(-1)}>Back</button>
      </div>
    );
  }

  if (!claim) return <p className="loading-msg">Loading claim…</p>;

  const actions = claim.allowed_actions || [];

  return (
    <div className="claim-detail">
      <button className="btn btn-sm btn-outline back-btn" onClick={() => navigate(-1)}>← Back</button>

      <div className="claim-detail-header">
        <h2>{claim.display_ref} — {claim.merchant}</h2>
        <StatusBadge status={claim.status} />
      </div>

      <ErrorBanner error={actionError} onDismiss={() => setActionError(null)} />

      <table className="detail-table">
        <tbody>
          <tr><th>Owner</th><td>{claim.owner_name}</td></tr>
          <tr><th>Category</th><td>{claim.category.replace("_", " ")}</td></tr>
          <tr><th>Amount</th><td>{formatINR(claim.amount)}</td></tr>
          <tr><th>Expense Date</th><td>{claim.expense_date}</td></tr>
          <tr><th>Description</th><td>{claim.description}</td></tr>
          <tr><th>Receipt</th><td>{claim.receipt_attached ? "Yes" : "No"}</td></tr>
          <tr><th>Submitted</th><td>{new Date(claim.created_at).toLocaleString()}</td></tr>
          {claim.decided_by_name && (
            <tr>
              <th>{claim.status === "REJECTED" ? "Rejected" : "Approved"} by</th>
              <td>{claim.decided_by_name} on {new Date(claim.decided_at).toLocaleString()}</td>
            </tr>
          )}
          {claim.rejection_reason && (
            <tr><th>Rejection Reason</th><td className="rejection-reason">{claim.rejection_reason}</td></tr>
          )}
          {claim.paid_by_name && (
            <tr>
              <th>Paid by</th>
              <td>{claim.paid_by_name} on {new Date(claim.paid_at).toLocaleString()}</td>
            </tr>
          )}
        </tbody>
      </table>

      {/* Action buttons — only rendered when present in allowed_actions (server-computed) */}
      <div className="claim-actions">
        {actions.includes("approve") && (
          <button
            className="btn btn-success"
            disabled={actionLoading}
            onClick={() => doAction("approve")}
          >
            Approve
          </button>
        )}

        {actions.includes("reject") && !showRejectInput && (
          <button
            className="btn btn-danger"
            disabled={actionLoading}
            onClick={() => setShowRejectInput(true)}
          >
            Reject
          </button>
        )}

        {actions.includes("reject") && showRejectInput && (
          <div className="reject-form">
            <textarea
              value={rejectReason}
              onChange={(e) => setRejectReason(e.target.value)}
              placeholder="Rejection reason (required)"
              rows={2}
            />
            <div>
              <button
                className="btn btn-danger"
                disabled={actionLoading || !rejectReason.trim()}
                onClick={() => doAction("reject", { reason: rejectReason })}
              >
                Confirm Reject
              </button>
              <button
                className="btn btn-outline"
                onClick={() => { setShowRejectInput(false); setRejectReason(""); }}
              >
                Cancel
              </button>
            </div>
          </div>
        )}

        {actions.includes("pay") && (
          <button
            className="btn btn-info"
            disabled={actionLoading}
            onClick={() => doAction("pay")}
          >
            Mark as Paid
          </button>
        )}
      </div>

      {/* AI Review panel — visible when user has ai_review in allowed_actions */}
      {actions.includes("ai_review") && (
        <AIReviewPanel
          review={review}
          loading={reviewLoading}
          error={reviewError}
          onRun={handleRunReview}
          canRun={true}
        />
      )}
    </div>
  );
}
