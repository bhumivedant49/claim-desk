/**
 * ErrorBanner — Displays HTTP status code, title, official definition,
 * and specific user-facing message with any validation field details.
 */
import React from "react";

const STATUS_DEFINITIONS = {
  400: {
    title: "Bad Request",
    definition: "The request cannot be processed due to invalid syntax, malformed parameters, or invalid format.",
  },
  401: {
    title: "Unauthorized",
    definition: "Authentication credentials are required or invalid (e.g., incorrect password or expired session token).",
  },
  403: {
    title: "Forbidden",
    definition: "Access is denied. Your current account role does not have permission to view or modify this resource.",
  },
  404: {
    title: "Not Found",
    definition: "The requested resource, record, or claim ID does not exist in the database.",
  },
  409: {
    title: "Conflict",
    definition: "The action conflicts with the current claim state (e.g., this claim has already been approved, rejected, or paid).",
  },
  422: {
    title: "Unprocessable Entity",
    definition: "The submitted data failed business validation rules (e.g., missing required fields, zero or negative amount, or future date).",
  },
  500: {
    title: "Internal Server Error",
    definition: "An unexpected error occurred on the application server while processing your request.",
  },
  503: {
    title: "Service Unavailable",
    definition: "The requested backend service or upstream AI provider is temporarily unavailable or rate limited.",
  },
};

const CODE_DEFINITIONS = {
  UNAUTHORIZED: {
    status: 401,
    title: "Unauthorized",
    definition: "Authentication credentials are required or your session has expired.",
  },
  INVALID_CREDENTIALS: {
    status: 401,
    title: "Unauthorized",
    definition: "The email address or password entered does not match our records.",
  },
  FORBIDDEN: {
    status: 403,
    title: "Forbidden",
    definition: "Access is denied. Your account role does not have permission to access or action this resource.",
  },
  NOT_FOUND: {
    status: 404,
    title: "Not Found",
    definition: "The requested claim or record could not be found.",
  },
  CONFLICT: {
    status: 409,
    title: "Conflict",
    definition: "State machine conflict. The requested transition is not permitted from the current claim state.",
  },
  INVALID_STATUS_CHANGE: {
    status: 409,
    title: "Conflict (Invalid Transition)",
    definition: "This state change is not allowed (for example, attempting to approve an already paid claim).",
  },
  VALIDATION_ERROR: {
    status: 422,
    title: "Validation Error",
    definition: "The submitted payload contains missing, malformed, or invalid fields.",
  },
  LLM_UNAVAILABLE: {
    status: 503,
    title: "Service Unavailable",
    definition: "The AI policy review service is temporarily unreachable. Please retry shortly.",
  },
  LLM_RATE_LIMITED: {
    status: 503,
    title: "Service Unavailable (Rate Limited)",
    definition: "The AI service has exceeded rate limits. Please wait a moment before trying again.",
  },
  NETWORK_ERROR: {
    status: 0,
    title: "Network Connection Error",
    definition: "Unable to establish a connection with the server. Please check your internet connection or server status.",
  },
};

export default function ErrorBanner({ error, onDismiss }) {
  if (!error) return null;

  // Normalise string error to object
  const errObj = typeof error === "string" ? { message: error } : error;

  // Resolve status code
  let status = errObj.status;
  if (!status && status !== 0) {
    if (errObj.code && CODE_DEFINITIONS[errObj.code]) {
      status = CODE_DEFINITIONS[errObj.code].status;
    }
  }

  // Resolve title
  const title =
    errObj.statusText ||
    (errObj.code && CODE_DEFINITIONS[errObj.code]?.title) ||
    (status && STATUS_DEFINITIONS[status]?.title) ||
    (status ? `HTTP ${status}` : "Error");

  // Resolve definition
  const definition =
    (errObj.code && CODE_DEFINITIONS[errObj.code]?.definition) ||
    (status && STATUS_DEFINITIONS[status]?.definition) ||
    "An unexpected error occurred while communicating with the server.";

  // Resolve user-friendly message sentence
  const sentence = errObj.message || "An unexpected error occurred. Please try again.";

  // Optional field details (e.g. 422 validation details)
  let detailList = null;
  if (Array.isArray(errObj.details) && errObj.details.length > 0) {
    detailList = (
      <ul className="error-detail-list">
        {errObj.details.map((d, i) => (
          <li key={i}>
            <strong>{d.loc ? `${d.loc}: ` : ""}</strong>
            {d.msg}
          </li>
        ))}
      </ul>
    );
  }

  return (
    <div className="error-banner" role="alert">
      <div className="error-banner-body">
        <div className="error-banner-header">
          <span className="error-badge">
            {status !== undefined && status !== null && status > 0
              ? `HTTP ${status} — ${title}`
              : title}
          </span>
          {errObj.code && <span className="error-code-badge">{errObj.code}</span>}
        </div>
        <div className="error-banner-definition">
          <strong>Definition:</strong> {definition}
        </div>
        <div className="error-banner-message">
          <strong>Message:</strong> {sentence}
        </div>
        {detailList}
      </div>
      {onDismiss && (
        <button className="error-dismiss" onClick={onDismiss} aria-label="Dismiss error">
          &times;
        </button>
      )}
    </div>
  );
}
