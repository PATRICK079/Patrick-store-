import { cookies } from "next/headers";

export const sessionCookie = "demostore_session";
export type Profile = { name: string; email: string };

export function storeFetch(path: string, options?: RequestInit, timeout = 5000) {
  return fetch((process.env.API_URL ?? "http://127.0.0.1:8000") + path, {
    ...options,
    cache: "no-store",
    signal: AbortSignal.timeout(timeout),
  });
}

export async function readCatalog<T>(path: string): Promise<T> {
  const response = await storeFetch(path);
  if (!response.ok) throw new Error("Catalog request failed with status " + response.status);
  return response.json();
}

export async function readProfile(): Promise<Profile | null> {
  const token = (await cookies()).get(sessionCookie)?.value;
  if (!token) return null;
  const response = await storeFetch("/auth/me", {
    headers: { Authorization: "Bearer " + token },
  }).catch(() => null);
  return response?.ok ? response.json() : null;
}
