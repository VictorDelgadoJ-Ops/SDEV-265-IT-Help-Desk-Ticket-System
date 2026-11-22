import { useCallback, useEffect, useState } from "react";

import { getMaintenanceRuns } from "../services/api.js";

const CHECK_LABELS = {
  "Backend validation tests": "Backend tests",
  "Frontend validation tests": "Login validation",
  "Frontend production build": "Frontend build",
  "Python dependency updates": "Python dependencies",
  "JavaScript dependency updates": "JavaScript dependencies",
};

function formatDate(value) {
  return new Date(value).toLocaleString(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

function getCheckLabel(status, conclusion) {
  if (status !== "completed") return "Running";
  if (conclusion === "success") return "Passed";
  if (conclusion === "failure" || conclusion === "cancelled") return "Needs attention";
  return "Skipped";
}

function getRunLabel(run) {
  if (run.status !== "completed") return "Running";
  return run.conclusion === "success" ? "Passed" : "Needs attention";
}

export default function MaintenanceLog() {
  const [runs, setRuns] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [error, setError] = useState("");

  const loadRuns = useCallback(async () => {
    setError("");
    setIsRefreshing(true);
    try {
      const result = await getMaintenanceRuns();
      setRuns(result.runs);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setIsLoading(false);
      setIsRefreshing(false);
    }
  }, []);

  useEffect(() => {
    loadRuns();
    const interval = window.setInterval(loadRuns, 5 * 60 * 1000);
    return () => window.clearInterval(interval);
  }, [loadRuns]);

  return (
    <section className="maintenance-card" aria-labelledby="maintenance-title">
      <div className="maintenance-heading">
        <div>
          <p className="eyebrow">AUTOMATED VALIDATION</p>
          <h2 id="maintenance-title">Maintenance check log</h2>
          <p>Runs on every push and pull request, and daily at 9:00 UTC.</p>
        </div>
        <button
          className="refresh-button"
          disabled={isRefreshing}
          onClick={loadRuns}
          type="button"
        >
          {isRefreshing ? "Refreshing..." : "Refresh log"}
        </button>
      </div>

      {error && <p className="maintenance-error" role="alert">{error}</p>}
      {isLoading ? (
        <p className="maintenance-empty" role="status">Loading GitHub Actions history...</p>
      ) : runs.length === 0 && !error ? (
        <p className="maintenance-empty">
          No workflow runs yet. The first run will appear after a push, pull request, or scheduled check.
        </p>
      ) : (
        <ol className="maintenance-runs">
          {runs.map((run) => (
            <li className="maintenance-run" key={run.id}>
              <div className="maintenance-run-heading">
                <div>
                  <span className={`maintenance-result result-${getRunLabel(run).toLowerCase().replaceAll(" ", "-")}`}>
                    {getRunLabel(run)}
                  </span>
                  <strong>{run.title}</strong>
                </div>
                <time dateTime={run.createdAt}>{formatDate(run.createdAt)}</time>
              </div>
              {run.checks.length > 0 ? (
                <ul className="maintenance-checks">
                  {run.checks.map((check) => (
                    <li key={check.name}>
                      <span>{CHECK_LABELS[check.name] || check.name}</span>
                      <span className={`maintenance-check-state state-${check.conclusion || check.status}`}>
                        {getCheckLabel(check.status, check.conclusion)}
                      </span>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="maintenance-empty">Check details will appear when the workflow starts.</p>
              )}
              <a href={run.url} rel="noreferrer" target="_blank">
                View run details and dependency report &rarr;
              </a>
            </li>
          ))}
        </ol>
      )}
      <p className="maintenance-footnote">
        Dependency findings are listed in the workflow run summary. The log refreshes automatically every 5 minutes.
      </p>
    </section>
  );
}
