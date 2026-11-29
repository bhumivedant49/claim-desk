import React from "react";

const CARDS_CONFIG = [
  { key: "all", label: "ALL CLAIMS", statusValue: "", accentClass: "accent-all" },
  { key: "SUBMITTED", label: "SUBMITTED", statusValue: "SUBMITTED", accentClass: "accent-submitted" },
  { key: "APPROVED", label: "APPROVED", statusValue: "APPROVED", accentClass: "accent-approved" },
  { key: "REJECTED", label: "REJECTED", statusValue: "REJECTED", accentClass: "accent-rejected" },
  { key: "PAID", label: "PAID", statusValue: "PAID", accentClass: "accent-paid" },
];

function formatINR(val) {
  const num = typeof val === "string" ? parseFloat(val) : val;
  if (isNaN(num)) return "₹0.00";
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(num);
}

export default function SummaryCards({ summary, selectedStatus, onSelectStatus, loading }) {
  if (loading && !summary) {
    return (
      <div className="summary-cards-grid" role="region" aria-label="Claims Summary Loading">
        {CARDS_CONFIG.map((cfg) => (
          <div key={cfg.key} className={`summary-card skeleton ${cfg.accentClass}`}>
            <div className="skeleton-label"></div>
            <div className="skeleton-count"></div>
            <div className="skeleton-amount"></div>
          </div>
        ))}
      </div>
    );
  }

  return (
    <div className="summary-cards-grid" role="region" aria-label="Claims Summary and Status Filter">
      {CARDS_CONFIG.map((cfg) => {
        const isSelected = selectedStatus === cfg.statusValue;
        const stat = summary ? summary[cfg.key] : null;
        const count = stat ? stat.count : 0;
        const amount = stat ? stat.total_amount : "0.00";
        const isZero = count === 0;

        return (
          <button
            key={cfg.key}
            type="button"
            className={`summary-card ${cfg.accentClass} ${isSelected ? "selected" : ""} ${isZero ? "zero-count" : ""}`}
            onClick={() => onSelectStatus(cfg.statusValue)}
            aria-pressed={isSelected}
            aria-label={`${cfg.label}: ${count} claims, total ${formatINR(amount)}`}
          >
            <span className="summary-card-label">{cfg.label}</span>
            <span className="summary-card-count">{count}</span>
            <span className="summary-card-amount">{formatINR(amount)}</span>
          </button>
        );
      })}
    </div>
  );
}
