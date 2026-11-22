async function checkHealth(path) {
  const startedAt = performance.now();
  try {
    const response = await fetch(path);
    return {
      status: response.ok ? "online" : "offline",
      latencyMs: Math.round(performance.now() - startedAt),
    };
  } catch {
    return { status: "offline", latencyMs: null };
  }
}

async function request(path, options = {}) {
  const response = await fetch(path, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...options.headers,
    },
  });
  const body = await response.json();

  if (!response.ok) {
    throw new Error(body.error || "Something went wrong. Please try again.");
  }

  return body;
}

export async function getServiceStatuses() {
  const [backend, database] = await Promise.all([
    checkHealth("/api/health"),
    checkHealth("/api/health/database"),
  ]);

  return { backend, database, checkedAt: new Date().toISOString() };
}

export async function getCurrentUser() {
  const response = await fetch("/api/auth/me");
  if (response.status === 401) {
    return null;
  }
  if (!response.ok) {
    throw new Error("Unable to load your account.");
  }

  const result = await response.json();
  return result.user;
}

export async function login(credentials) {
  return request("/api/auth/login", {
    method: "POST",
    body: JSON.stringify(credentials),
  });
}

export async function register(account) {
  return request("/api/auth/register", {
    method: "POST",
    body: JSON.stringify(account),
  });
}

export async function logout() {
  return request("/api/auth/logout", { method: "POST" });
}
