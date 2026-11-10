async function checkHealth(path) {
  try {
    const response = await fetch(path);
    if (!response.ok) {
      return "offline";
    }

    return "online";
  } catch {
    return "offline";
  }
}

export async function getServiceStatuses() {
  const [backend, database] = await Promise.all([
    checkHealth("/api/health"),
    checkHealth("/api/health/database"),
  ]);

  return { backend, database };
}
