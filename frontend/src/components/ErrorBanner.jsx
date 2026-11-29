/**
 * ErrorBanner — maps API error codes to user-friendly messages.
 * Never shows raw stack traces or backend internals.
 */
export default function ErrorBanner({ error, onDismiss }) {
  if (!error) return null;

  const messages = {
    UNAUTHORIZED: "Your session has expired. Please log in again.",
    FORBIDDEN: "You aren't allowed to do that.",
    NOT_FOUND: "That resource was not found.",
    INVALID_STATUS_CHANGE:
      "That status change isn't allowed (the claim may have already been actioned).",
    VALIDATION_ERROR: "Please check your input and try again.",
    LLM_UNAVAILABLE: "AI review is temporarily unavailable, please try again.",
    LLM_RATE_LIMITED: "AI review is temporarily unavailable, please try again.",
    NETWORK_ERROR: "Cannot reach the server. Check your connection.",
  };

  // If validation error has field-level details, list them
  let detail = null;
  if (error.code === "VALIDATION_ERROR" && Array.isArray(error.details)) {
    detail = (
      <ul className="error-detail-list">
        {error.details.map((d, i) => (
          <li key={i}>{d.loc ? `${d.loc}: ` : ""}{d.msg}</li>
        ))}
      </ul>
    );
  }

  const friendlyMsg = messages[error.code] || error.message || "An unexpected error occurred.";

  return (
    <div className="error-banner" role="alert">
      <span>{friendlyMsg}</span>
      {detail}
      {onDismiss && (
        <button className="error-dismiss" onClick={onDismiss} aria-label="Dismiss error">
          &times;
        </button>
      )}
    </div>
  );
}
