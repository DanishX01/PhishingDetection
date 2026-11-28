const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

async function handleResponse(response) {
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const message =
      typeof data.detail === "string"
        ? data.detail
        : Array.isArray(data.detail)
          ? data.detail.map((e) => e.msg).join(", ")
          : `Request failed with status ${response.status}`;
    throw new Error(message);
  }
  return data;
}

export async function scanUrl(url) {
  const res = await fetch(`${API_BASE_URL}/api/scan`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ url }),
  });
  return handleResponse(res);
}

export async function scanQrCode(file) {
  const formData = new FormData();
  formData.append("file", file);
  const res = await fetch(`${API_BASE_URL}/api/qr-scan`, {
    method: "POST",
    body: formData,
  });
  return handleResponse(res);
}

export async function fetchDashboardStats() {
  const res = await fetch(`${API_BASE_URL}/api/dashboard`);
  return handleResponse(res);
}

export async function fetchHistory(limit = 50) {
  const res = await fetch(`${API_BASE_URL}/api/history?limit=${limit}`);
  return handleResponse(res);
}

export async function fetchScanDetail(scanId) {
  const res = await fetch(`${API_BASE_URL}/api/history/${scanId}`);
  return handleResponse(res);
}

export async function fetchModelMetrics() {
  const res = await fetch(`${API_BASE_URL}/api/model-metrics`);
  return handleResponse(res);
}

export async function fetchHealth() {
  const res = await fetch(`${API_BASE_URL}/api/health`);
  return handleResponse(res);
}
