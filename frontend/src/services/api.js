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

export async function getTickets(filters = {}) {
  const searchParams = new URLSearchParams();
  Object.entries(filters).forEach(([key, value]) => {
    if (typeof value === "string" && value.trim()) {
      searchParams.set(key, value.trim());
    }
  });
  const query = searchParams.toString();
  return request(query ? `/api/tickets?${query}` : "/api/tickets");
}

export async function getTicketMetrics() {
  return request("/api/tickets/metrics");
}

export async function getTicketOptions() {
  return request("/api/tickets/options");
}

export async function createTicket(ticket) {
  return request("/api/tickets", {
    method: "POST",
    body: JSON.stringify(ticket),
  });
}

export async function claimTicket(ticketId) {
  return request(`/api/tickets/${ticketId}/claim`, { method: "POST" });
}

export async function updateTicket(ticketId, changes) {
  return request(`/api/tickets/${ticketId}`, {
    method: "PATCH",
    body: JSON.stringify(changes),
  });
}

export async function getTicketComments(ticketId) {
  return request(`/api/tickets/${ticketId}/comments`);
}

export async function addTicketComment(ticketId, text) {
  return request(`/api/tickets/${ticketId}/comments`, {
    method: "POST",
    body: JSON.stringify({ text }),
  });
}
