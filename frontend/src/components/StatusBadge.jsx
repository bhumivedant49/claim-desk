const STATUS_CLASSES = {
  SUBMITTED: "badge-submitted",
  APPROVED: "badge-approved",
  PAID: "badge-paid",
  REJECTED: "badge-rejected",
};

export default function StatusBadge({ status }) {
  return (
    <span className={`status-badge ${STATUS_CLASSES[status] || ""}`}>
      {status}
    </span>
  );
}
