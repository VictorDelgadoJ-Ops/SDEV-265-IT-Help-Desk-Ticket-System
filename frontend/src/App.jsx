import { useCallback, useEffect, useState } from "react";

import {
  getCurrentUser,
  getServiceStatuses,
  login,
  logout,
  register,
} from "./services/api.js";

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

function ServiceStatuses({ statuses, onRefresh, isRefreshing }) {
  return (
    <section className="services-section" aria-labelledby="services-title">
      <div className="section-heading">
        <div>
          <p className="eyebrow">SYSTEM OVERVIEW</p>
          <h2 id="services-title">Service status</h2>
        </div>
        <button
          className="refresh-button"
          onClick={onRefresh}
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
    let active = true;
    Promise.all([getCurrentUser(), getServiceStatuses()])
      .then(([currentUser, currentStatuses]) => {
        if (active) {
          setUser(currentUser);
          setView(currentUser ? "dashboard" : "home");
          setStatuses(currentStatuses);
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
  }, []);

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
          Receptionist&apos;s Desk<span>.</span>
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
            <section className="welcome-panel dashboard-welcome">
              <p className="eyebrow">{user.role.toUpperCase()} WORKSPACE</p>
              <h1>Welcome, {user.firstName}</h1>
              <p>
                You&apos;re signed in as {user.email}. Your help desk workspace is ready.
              </p>
            </section>
            <ServiceStatuses
              isRefreshing={isRefreshing}
              onRefresh={refreshStatuses}
              statuses={statuses}
            />
            <section className="next-step">
              <div>
                <h2>Ticket requests are coming soon</h2>
                <p>
                  Your account is ready. Ticket submission and support tools are the next step.
                </p>
              </div>
              <span className="progress-label">IN PROGRESS</span>
            </section>
          </>
        ) : (
          <>
            <section className="welcome-panel">
              <p className="eyebrow">IT SUPPORT PORTAL</p>
              <h1>Welcome to the Receptionist&apos;s Desk</h1>
              <p>
                Sign in to your help desk workspace, request IT support, or join the team as a
                technician.
              </p>
              <div className="welcome-actions">
                <button className="primary-button" onClick={() => setView("login")} type="button">
                  Sign in
                </button>
                <button
                  className="secondary-button"
                  onClick={() => setView("register")}
                  type="button"
                >
                  Create account
                </button>
              </div>
            </section>

            <ServiceStatuses
              isRefreshing={isRefreshing}
              onRefresh={refreshStatuses}
              statuses={statuses}
            />
            <section className="next-step">
              <div>
                <h2>Support for your IT needs</h2>
                <p>Create an account to get started. Technicians can register with a team account.</p>
              </div>
              <span className="progress-label">GET STARTED</span>
            </section>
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
