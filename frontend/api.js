export async function request(path, method = "GET", body, token) {
  const headers = {};
  if (token) headers.Authorization = "Bearer " + token;
  if (body && !(body instanceof URLSearchParams)) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(body);
  }

  const response = await fetch(path, { method, body, headers });
  if (response.status === 204) return;
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = typeof data?.detail === "string" ? data.detail : "Проверьте введённые данные";
    const error = new Error(response.status >= 500 ? "Ошибка сервера" : detail);
    error.status = response.status;
    throw error;
  }
  return data;
}
