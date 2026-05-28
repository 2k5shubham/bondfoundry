// Thin fetch wrapper. Carries the active tenant id from the tenant store
// on every request so engine + agent both see consistent scope.

import { useTenantStore } from "./stores/tenant";

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const tenant = useTenantStore();
  const headers = new Headers(init.headers);
  if (!headers.has("Content-Type") && init.body) headers.set("Content-Type", "application/json");
  if (tenant.activeTenantId) headers.set("X-Tenant-Id", tenant.activeTenantId);
  const res = await fetch(path, { ...init, headers, credentials: "include" });
  if (!res.ok) {
    const detail = await res.text();
    throw new Error(`${res.status} ${res.statusText} — ${detail}`);
  }
  if (res.status === 204) return undefined as unknown as T;
  return (await res.json()) as T;
}

export const api = {
  get: <T,>(path: string) => request<T>(path),
  post: <T,>(path: string, body?: unknown) =>
    request<T>(path, { method: "POST", body: body !== undefined ? JSON.stringify(body) : null }),
  patch: <T,>(path: string, body?: unknown) =>
    request<T>(path, { method: "PATCH", body: body !== undefined ? JSON.stringify(body) : null }),
};

// Streaming chat via Server-Sent Events. The agent emits one JSON object
// per `data:` line; the caller receives them as they arrive.
export async function streamChat(
  sessionId: string,
  message: string,
  onEvent: (evt: any) => void,
): Promise<void> {
  const tenant = useTenantStore();
  const res = await fetch("/chat/stream", {
    method: "POST",
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      ...(tenant.activeTenantId ? { "X-Tenant-Id": tenant.activeTenantId } : {}),
    },
    body: JSON.stringify({ session_id: sessionId, message }),
  });
  if (!res.body) throw new Error("no stream body");
  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buf = "";
  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buf += decoder.decode(value, { stream: true });
    let idx;
    while ((idx = buf.indexOf("\n\n")) >= 0) {
      const block = buf.slice(0, idx);
      buf = buf.slice(idx + 2);
      for (const line of block.split("\n")) {
        if (line.startsWith("data:")) {
          try { onEvent(JSON.parse(line.slice(5).trim())); } catch { /* ignore */ }
        }
      }
    }
  }
}
