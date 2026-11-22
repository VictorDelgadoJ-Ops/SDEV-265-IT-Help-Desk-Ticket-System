import { useCallback, useEffect, useState } from "react";

import {
  getCurrentUser,
  getServiceStatuses,
  login,
  logout,
  register,
} from "./services/api.js";
import MaintenanceLog from "./components/MaintenanceLog.jsx";
import Workspace from "./pages/Workspace.jsx";

function StatusCard({ title, description, check }) {
  const isOnline = check.status === "online";
  const isChecking = check.status === "checking";
  const label = isOnline ? "Connected" : isChecking ? "Checking..." : "Unavailable";

  return (
    <article className="status-card">
      <div className="status-card-copy">
        <h3>{title}</h3>
        <p>{description}</p>
      </div>
      <div className="status-card-meta">
        <span className={`status-pill is-${check.status}`}>
          <span className="status-dot" aria-hidden="true" />
          {label}
        </span>
        <span className="latency-value">
          {check.latencyMs === null ? "--" : `${check.latencyMs} ms`}
        </span>
      </div>
    </article>
  );
}

function ResponseTimeChart({ history }) {
  const width = 560;
  const height = 180;
  const padding = { top: 12, right: 12, bottom: 24, left: 40 };
  const graphWidth = width - padding.left - padding.right;
  const graphHeight = height - padding.top - padding.bottom;
  const samples = history.slice(-20);
  const values = samples.flatMap((sample) =>
    [sample.backend.latencyMs, sample.database.latencyMs].filter(
      (value) => value !== null,
    ),
  );
  const maxLatency = Math.max(100, ...values);

  function getPoint(index, latency) {
    return {
      x: padding.left + (samples.length < 2 ? 0 : (index / (samples.length - 1)) * graphWidth),
      y: padding.top + graphHeight - (latency / maxLatency) * graphHeight,
    };
  }

  function getSegments(service) {
    const segments = [];
    let segment = [];

    samples.forEach((sample, index) => {
      const latency = sample[service].latencyMs;
      if (latency === null) {
        if (segment.length) segments.push(segment);
        segment = [];
      } else {
        segment.push(getPoint(index, latency));
      }
    });
    if (segment.length) segments.push(segment);
    return segments;
  }

  return (
    <section className="monitor-card chart-card" aria-labelledby="response-chart-title">
      <div className="monitor-section-heading">
        <div>
          <p className="eyebrow">PERFORMANCE</p>
          <h2 id="response-chart-title">Health check response time</h2>
        </div>
        <span className="chart-window">Last {samples.length} checks</span>
      </div>
      <div className="chart-legend" aria-label="Chart legend">
        <span><i className="legend-swatch api-swatch" />Flask API</span>
        <span><i className="legend-swatch database-swatch" />Database</span>
      </div>
      {samples.length === 0 ? (
        <p className="chart-empty">Waiting for the first health check...</p>
      ) : (
        <div className="chart-scroll">
          <svg
            className="response-chart"
            viewBox={`0 0 ${width} ${height}`}
            role="img"
            aria-label={`Response time graph for the latest ${samples.length} browser health checks`}
          >
            {[0, 0.5, 1].map((fraction) => {
              const y = padding.top + graphHeight * fraction;
              const value = Math.round(maxLatency * (1 - fraction));
              return (
                <g key={fraction}>
                  <line
                    className="chart-grid-line"
                    x1={padding.left}
                    x2={width - padding.right}
                    y1={y}
                    y2={y}
                  />
                  <text className="chart-axis-label" x="0" y={y + 4}>
                    {value} ms
                  </text>
                </g>
              );
            })}
            {["backend", "database"].map((service) =>
              getSegments(service).map((segment, segmentIndex) => (
                <polyline
                  className={`chart-line ${service}-line`}
                  key={`${service}-${segmentIndex}`}
                  points={segment.map(({ x, y }) => `${x},${y}`).join(" ")}
                />
              )),
            )}
            {samples.flatMap((sample, index) =>
              ["backend", "database"].map((service) => {
                const latency = sample[service].latencyMs;
                if (latency === null) return null;
                const point = getPoint(index, latency);
                return (
                  <circle
                    className={`chart-point ${service}-point`}
                    key={`${service}-${index}`}
                    cx={point.x}
                    cy={point.y}
                    r="3"
                  >
                    <title>
                      {service === "backend" ? "Flask API" : "Database"}: {latency} ms
                    </title>
                  </circle>
                );
              }),
            )}
          </svg>
        </div>
      )}
      <p className="chart-note">
        Measured from this browser. Samples are kept for this page session only.
      </p>
    </section>
  );
}

function RecentChecks({ history }) {
  const recentChecks = history.slice(-5).reverse();

  return (
    <section className="monitor-card checks-card" aria-labelledby="recent-checks-title">
      <div className="monitor-section-heading">
        <div>
          <p className="eyebrow">ACTIVITY</p>
          <h2 id="recent-checks-title">Recent checks</h2>
        </div>
        <span className="chart-window">Auto-check every 30 sec</span>
      </div>
      {recentChecks.length === 0 ? (
        <p className="chart-empty">No checks recorded yet.</p>
      ) : (
        <ul className="check-log">
          {recentChecks.map((sample) => {
            const allOnline =
              sample.backend.status === "online" && sample.database.status === "online";
            return (
              <li className="check-log-row" key={sample.checkedAt}>
                <span className={`check-log-indicator ${allOnline ? "is-online" : "is-offline"}`} />
                <time dateTime={sample.checkedAt}>
                  {new Date(sample.checkedAt).toLocaleTimeString()}
                </time>
                <span>{allOnline ? "All systems operational" : "Service issue detected"}</span>
                <span className="check-log-latency">
                  API {sample.backend.latencyMs === null ? "--" : `${sample.backend.latencyMs} ms`}
                </span>
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}

function ServiceStatuses({ statuses, history, onRefresh, isRefreshing }) {
  const onlineCount = [statuses.backend, statuses.database].filter(
    (check) => check.status === "online",
  ).length;
  const isChecking = statuses.backend.status === "checking" || statuses.database.status === "checking";
  const allOnline = onlineCount === 2;
  const overallLabel = isChecking
    ? "Checking services"
    : `${onlineCount}/2 services online`;
  const overallClass = isChecking ? "is-checking" : allOnline ? "is-online" : "is-offline";
  const lastChecked = statuses.checkedAt
    ? new Date(statuses.checkedAt).toLocaleTimeString()
    : "Waiting for first check";

  return (
    <section className="services-section" aria-labelledby="services-title">
      <div className="section-heading monitor-heading">
        <div className="monitor-title">
          <p className="eyebrow">SYSTEM MONITOR</p>
          <h2 id="services-title">Help desk service health</h2>
          <p className="monitor-subtitle">Automatic API and database checks every 30 seconds</p>
        </div>
        <div className="monitor-controls">
          <span className={`overall-status ${overallClass}`}>
            <span className="status-dot" aria-hidden="true" />
            {overallLabel}
          </span>
          <button
            className="refresh-button"
            onClick={onRefresh}
            disabled={isRefreshing}
            type="button"
          >
            {isRefreshing ? "Checking..." : "Run checks"}
          </button>
        </div>
      </div>

      <div className="status-list" aria-live="polite">
        <StatusCard
          title="Flask API"
          description="Application and authentication endpoints"
          check={statuses.backend}
        />
        <StatusCard
          title="PostgreSQL database"
          description="Database connectivity and query check"
          check={statuses.database}
        />
      </div>
      <p className="last-checked">Last checked at {lastChecked}</p>
      <div className="monitor-grid">
        <ResponseTimeChart history={history} />
        <RecentChecks history={history} />
      </div>
    </section>
  );
}

function AuthForm({ mode, onBack, onAuthenticated }) {
  const isRegistering = mode === "register";
  const [values, setValues] = useState({
    firstName: "",
    lastName: "",
    email: "",
    password: "",
    role: "User",
  });
  const [error, setError] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  function updateField(event) {
    setValues((current) => ({ ...current, [event.target.name]: event.target.value }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setIsSubmitting(true);

    try {
      const result = isRegistering ? await register(values) : await login(values);
      onAuthenticated(result.user);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <section className="auth-card" aria-labelledby="auth-title">
      <button className="text-button back-button" onClick={onBack} type="button">
        &larr; Back
      </button>
      <p className="eyebrow">{isRegistering ? "JOIN THE HELP DESK" : "WELCOME BACK"}</p>
      <h1 id="auth-title">{isRegistering ? "Create your account" : "Sign in"}</h1>
      <p className="auth-intro">
        {isRegistering
          ? "Create an account to get help or join the support team."
          : "Sign in to continue to your help desk workspace."}
      </p>

      <form className="auth-form" onSubmit={handleSubmit}>
        {isRegistering && (
          <>
            <label>
              First name
              <input
                autoComplete="given-name"
                maxLength="100"
                name="firstName"
                onChange={updateField}
                required
                value={values.firstName}
              />
            </label>
            <label>
              Last name
              <input
                autoComplete="family-name"
                maxLength="100"
                name="lastName"
                onChange={updateField}
                required
                value={values.lastName}
              />
            </label>
          </>
        )}
        <label>
          Email
          <input
            autoComplete="email"
            maxLength="255"
            name="email"
            onChange={updateField}
            required
            type="email"
            value={values.email}
          />
        </label>
        <label>
          Password
          <input
            autoComplete={isRegistering ? "new-password" : "current-password"}
            maxLength="128"
            minLength={isRegistering ? "8" : undefined}
            name="password"
            onChange={updateField}
            required
            type="password"
            value={values.password}
          />
        </label>
        {isRegistering && (
          <label>
            Account type
            <select name="role" onChange={updateField} value={values.role}>
              <option value="User">User</option>
              <option value="Technician">Technician</option>
            </select>
          </label>
        )}
        {error && (
          <p className="form-error" role="alert">
            {error}
          </p>
        )}
        <button className="primary-button submit-button" disabled={isSubmitting} type="submit">
          {isSubmitting
            ? "Please wait..."
            : isRegistering
              ? "Create account"
              : "Sign in"}
        </button>
      </form>

      <p className="auth-switch">
        {isRegistering ? "Already have an account?" : "New to the help desk?"}{" "}
        <button className="text-button" onClick={onBack} type="button">
          {isRegistering ? "Sign in" : "Create account"}
        </button>
      </p>
    </section>
  );
}

export default function App() {
  const [user, setUser] = useState(null);
  const [view, setView] = useState("home");
  const [isLoading, setIsLoading] = useState(true);
  const [startupError, setStartupError] = useState("");
  const [statuses, setStatuses] = useState({
    backend: { status: "checking", latencyMs: null },
    database: { status: "checking", latencyMs: null },
    checkedAt: null,
  });
  const [healthHistory, setHealthHistory] = useState([]);
  const [isRefreshing, setIsRefreshing] = useState(false);

  const recordHealthCheck = useCallback((result) => {
    setStatuses(result);
    setHealthHistory((current) => [...current, result].slice(-20));
  }, []);

  const refreshStatuses = useCallback(async () => {
    setIsRefreshing(true);
    try {
      recordHealthCheck(await getServiceStatuses());
    } finally {
      setIsRefreshing(false);
    }
  }, [recordHealthCheck]);

  useEffect(() => {
    let active = true;
    Promise.all([getCurrentUser(), getServiceStatuses()])
      .then(([currentUser, healthCheck]) => {
        if (active) {
          setUser(currentUser);
          setView(currentUser ? "dashboard" : "home");
          recordHealthCheck(healthCheck);
        }
      })
      .catch(() => {
        if (active) {
          setStartupError("Could not connect to the help desk service. You can still view this page.");
        }
      })
      .finally(() => {
        if (active) {
          setIsLoading(false);
        }
      });

    return () => {
      active = false;
    };
  }, [recordHealthCheck]);

  useEffect(() => {
    const interval = window.setInterval(() => {
      getServiceStatuses().then(recordHealthCheck);
    }, 30_000);
    return () => window.clearInterval(interval);
  }, [recordHealthCheck]);

  async function handleLogout() {
    try {
      await logout();
      setUser(null);
      setView("home");
      setStartupError("");
    } catch (error) {
      setStartupError(error.message);
    }
  }

  if (isLoading) {
    return (
      <div className="loading-screen" role="status">
        Loading your help desk...
      </div>
    );
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <a
          className="brand"
          href="/"
          onClick={(event) => {
            event.preventDefault();
            setView(user ? "dashboard" : "home");
          }}
        >
          IT Help Desk<span>.</span>
        </a>
        {user ? (
          <div className="account-nav">
            <span className="account-name">
              {user.firstName} <span className="role-tag">{user.role}</span>
            </span>
            <button className="text-button" onClick={handleLogout} type="button">
              Sign out
            </button>
          </div>
        ) : (
          <div className="account-nav">
            <button className="text-button" onClick={() => setView("login")} type="button">
              Sign in
            </button>
            <button className="primary-button nav-create" onClick={() => setView("register")} type="button">
              Create account
            </button>
          </div>
        )}
      </header>

      <main className={view === "login" || view === "register" ? "auth-content" : "main-content"}>
        {startupError && (
          <p className="startup-error" role="status">
            {startupError}
          </p>
        )}
        {view === "login" || view === "register" ? (
          <AuthForm
            key={view}
            mode={view}
            onBack={() => setView(view === "register" ? "login" : "home")}
            onAuthenticated={(authenticatedUser) => {
              setUser(authenticatedUser);
              setView("dashboard");
            }}
          />
        ) : user && view === "dashboard" ? (
          <>
            <Workspace user={user} />
            <ServiceStatuses
              history={healthHistory}
              isRefreshing={isRefreshing}
              onRefresh={refreshStatuses}
              statuses={statuses}
            />
            {user.role === "Manager" && <MaintenanceLog />}
          </>
        ) : (
          <>
            <section className="welcome-panel">
              <p className="eyebrow">IT SUPPORT, MADE SIMPLE</p>
              <h1>Your IT team, one request away.</h1>
              <p>
                Get help with the technology you rely on. Submit a request, keep an eye on progress,
                and get back to what matters.
              </p>
              <div className="welcome-actions">
                <button className="primary-button" onClick={() => setView("login")} type="button">
                  Get support
                </button>
                <button
                  className="secondary-button"
                  onClick={() => setView("register")}
                  type="button"
                >
                  Join as a technician
                </button>
              </div>
              <span className="home-note">A clearer path from IT issue to resolution.</span>
            </section>

            <section className="home-features" aria-label="Help desk services">
              <article className="home-feature">
                <span className="feature-number">01</span>
                <h2>Tell us what happened</h2>
                <p>Share the details and route your issue to the right support category.</p>
              </article>
              <article className="home-feature">
                <span className="feature-number">02</span>
                <h2>Follow your request</h2>
                <p>See who is working on your ticket and where it stands.</p>
              </article>
              <article className="home-feature">
                <span className="feature-number">03</span>
                <h2>Get back to work</h2>
                <p>Our support team keeps requests moving toward a resolution.</p>
              </article>
            </section>

            <ServiceStatuses
              history={healthHistory}
              isRefreshing={isRefreshing}
              onRefresh={refreshStatuses}
              statuses={statuses}
            />
          </>
        )}

        <footer className="footer">
          <span>IT Help Desk</span>
          <span>Local development</span>
        </footer>
      </main>
    </div>
  );
}
