import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api.js";
import ErrorBanner from "../components/ErrorBanner.jsx";

const CATEGORIES = ["MEALS", "CLIENT_ENTERTAINMENT", "TRAVEL", "OTHER"];

function todayStr() {
  return new Date().toISOString().slice(0, 10);
}

export default function NewClaimPage() {
  const navigate = useNavigate();
  const [form, setForm] = useState({
    category: "MEALS",
    amount: "",
    expense_date: todayStr(),
    merchant: "",
    description: "",
    receipt_attached: false,
  });
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);

  function set(field, value) {
    setForm((f) => ({ ...f, [field]: value }));
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    const { data, error: err } = await api.post("/claims", {
      ...form,
      amount: parseFloat(form.amount),
    });
    setLoading(false);
    if (err) { setError(err); return; }
    navigate(`/claims/${data.id}`);
  }

  return (
    <div className="form-page">
      <h2>Submit New Claim</h2>
      <ErrorBanner error={error} onDismiss={() => setError(null)} />
      <form onSubmit={handleSubmit} className="claim-form">
        <label>
          Category
          <select value={form.category} onChange={(e) => set("category", e.target.value)} required>
            {CATEGORIES.map((c) => (
              <option key={c} value={c}>
                {c.replace("_", " ")}
              </option>
            ))}
          </select>
        </label>

        <label>
          Amount (₹)
          <input
            type="number"
            step="0.01"
            min="0.01"
            value={form.amount}
            onChange={(e) => set("amount", e.target.value)}
            required
            placeholder="0.00"
          />
        </label>

        <label>
          Expense Date
          <input
            type="date"
            value={form.expense_date}
            max={todayStr()}
            onChange={(e) => set("expense_date", e.target.value)}
            required
          />
        </label>

        <label>
          Merchant
          <input
            type="text"
            value={form.merchant}
            onChange={(e) => set("merchant", e.target.value)}
            required
            placeholder="Restaurant, hotel, vendor…"
          />
        </label>

        <label>
          Description
          <textarea
            value={form.description}
            onChange={(e) => set("description", e.target.value)}
            required
            rows={3}
            placeholder="Purpose of the expense…"
          />
        </label>

        <label className="checkbox-label">
          <input
            type="checkbox"
            checked={form.receipt_attached}
            onChange={(e) => set("receipt_attached", e.target.checked)}
          />
          Receipt attached
        </label>

        <div className="form-actions">
          <button type="button" className="btn btn-outline" onClick={() => navigate(-1)}>Cancel</button>
          <button type="submit" className="btn btn-primary" disabled={loading}>
            {loading ? "Submitting…" : "Submit Claim"}
          </button>
        </div>
      </form>
    </div>
  );
}
