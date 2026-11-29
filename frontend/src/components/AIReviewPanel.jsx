import { useState } from "react";

const REC_CLASSES = {
  APPROVE: "rec-approve",
  REJECT: "rec-reject",
  NEEDS_INFO: "rec-needs-info",
};

function ToolCallRow({ call }) {
  const [open, setOpen] = useState(false);
  return (
    <li className="tool-call-row">
      <button className="tool-call-toggle" onClick={() => setOpen((o) => !o)}>
        <span className={`tool-ok ${call.ok ? "ok" : "fail"}`}>{call.ok ? "✓" : "✗"}</span>
        {" "}Step {call.step}: <strong>{call.tool}</strong>
        {" "}<span className="tool-args">{JSON.stringify(call.args)}</span>
        {" "}{open ? "▲" : "▼"}
      </button>
      {open && (
        <pre className="tool-result">{JSON.stringify(call.result, null, 2)}</pre>
      )}
    </li>
  );
}

/**
 * AIReviewPanel — renders the structured AI review result.
 * All text is rendered as plain text via React — never dangerouslySetInnerHTML.
 */
export default function AIReviewPanel({ review, loading, error, onRun, canRun }) {
  const result = review?.result;

  return (
    <section className="ai-review-panel">
      <div className="ai-review-header">
        <h3>AI Policy Review</h3>
        {canRun && (
          <button className="btn btn-primary" onClick={onRun} disabled={loading}>
            {loading ? "Running…" : "Run AI Review"}
          </button>
        )}
      </div>

      {loading && <p className="loading-msg">Running AI review, please wait…</p>}

      {error && (
        <p className="error-inline">
          {error.code === "LLM_UNAVAILABLE" || error.code === "LLM_RATE_LIMITED"
            ? "AI review is temporarily unavailable, please try again."
            : error.message || "AI review failed."}
        </p>
      )}

      {!result && !loading && !error && (
        <p className="ai-no-review">No AI review has been run for this claim yet.</p>
      )}

      {result && (
        <>
          <div className="ai-meta">
            <span className="ai-type">{result.review_type}</span>
            {result.recommendation && (
              <span className={`rec-badge ${REC_CLASSES[result.recommendation] || ""}`}>
                {result.recommendation}
              </span>
            )}
            <span className="ai-model">Model: {result.model}</span>
          </div>

          <p className="ai-summary">{result.summary}</p>

          {result.violations && result.violations.length > 0 && (
            <div className="ai-violations">
              <strong>Violations</strong>
              <ul>
                {result.violations.map((v, i) => (
                  <li key={i}>
                    <span className="violation-rule">[{v.rule}]</span> {v.explanation}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {result.security_flags && result.security_flags.length > 0 && (
            <div className="ai-security-flags">
              <strong>Security Flags</strong>
              <ul>
                {result.security_flags.map((f, i) => (
                  <li key={i} className="flag-item">{f}</li>
                ))}
              </ul>
            </div>
          )}

          {result.tool_calls && result.tool_calls.length > 0 && (
            <details className="tool-calls-section">
              <summary>Tool Calls ({result.tool_calls.length})</summary>
              <ul className="tool-calls-list">
                {result.tool_calls.map((c, i) => (
                  <ToolCallRow key={i} call={c} />
                ))}
              </ul>
            </details>
          )}

          <p className="ai-timestamp">Reviewed at: {result.created_at}</p>
        </>
      )}
    </section>
  );
}
