import { useCallback, useEffect, useState } from "react";

import { getServiceStatuses } from "./services/api.js";

function StatusCard({ title, description, status }) {
  const isOnline = status === "online";
  const isChecking = status === "checking";
  const label = isOnline ? "Connected" : isChecking ? "Checking..." : "Unavailable";

  return (
    <article className="status-card">
      <div>
        <h3>{title}</h3>
        <p>{description}</p>
      </div>
      <span className={`status-pill is-${status}`}>
        <span className="status-dot" aria-hidden="true" />
        {label}
      </span>
    </article>
  );
}

export default function App() {
  const [statuses, setStatuses] = useState({
    backend: "checking",
    database: "checking",
  });
  const [isRefreshing, setIsRefreshing] = useState(false);

  const refreshStatuses = useCallback(async () => {
    setIsRefreshing(true);
    setStatuses(await getServiceStatuses());
    setIsRefreshing(false);
  }, []);

  useEffect(() => {
    refreshStatuses();
  }, [refreshStatuses]);

  return (
    <div className="app-shell">
      <header className="topbar">
        <a className="brand" href="/" aria-label="Receptionist's Desk home">
          Receptionist's Desk<span>.</span>
        </a>
        <span className="environment-label">
          <span className="environment-dot" aria-hidden="true" />
          Local environment
        </span>
      </header>

      <main className="main-content">
        <section className="welcome-panel" aria-labelledby="welcome-title">
          <p className="eyebrow">IT SUPPORT PORTAL</p>
          <h1 id="welcome-title">Welcome to the Receptionist's Desk</h1>
          <p>
            The portal is being set up for your organization. Check the service
            status below while ticket requests are in development.
          </p>
        </section>

        <section className="services-section" aria-labelledby="services-title">
          <div className="section-heading">
            <div>
              <p className="eyebrow">SYSTEM OVERVIEW</p>
              <h2 id="services-title">Service status</h2>
            </div>
            <button
              className="refresh-button"
              onClick={refreshStatuses}
              disabled={isRefreshing}
              type="button"
            >
              {isRefreshing ? "Checking..." : "Refresh"}
            </button>
          </div>

          <div className="status-list" aria-live="polite">
            <StatusCard
              title="Flask API"
              description="Handles requests from the help desk portal"
              status={statuses.backend}
            />
            <StatusCard
              title="PostgreSQL database"
              description="Stores help desk system data"
              status={statuses.database}
            />
          </div>
        </section>

        <section className="next-step">
          <div>
            <h2>Ticket requests are coming soon</h2>
            <p>
              Ticket submission and sign-in will be connected when their backend
              API routes are ready.
            </p>
          </div>
          <span className="progress-label">IN PROGRESS</span>
        </section>

        <footer className="footer">
          <span>IT Help Desk</span>
          <span>Local development</span>
        </footer>
      </main>
    </div>
  );
}
