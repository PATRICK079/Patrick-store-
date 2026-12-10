"use server";

import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { sessionCookie, storeFetch } from "../store-api";

const verificationCookie = "demostore_email_verification";
const verificationPage = "/account?mode=verify";

function cookieOptions(maxAge: number) {
  return {
    httpOnly: true,
    secure: process.env.DEMO_STORE_SECURE_COOKIES === "true",
    sameSite: "lax" as const,
    maxAge,
    path: "/",
  };
}

async function post(path: string, body: object, token?: string) {
  return storeFetch(path, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: "Bearer " + token } : {}),
    },
    body: JSON.stringify(body),
  }, 15000).catch(() => null);
}

async function authenticate(form: FormData, registration: boolean) {
  const page = registration ? "/account?mode=register" : "/account";
  const email = String(form.get("email") ?? "").trim();
  const password = String(form.get("password") ?? "");
  const name = String(form.get("name") ?? "").trim();
  const response = await post(registration ? "/auth/register" : "/auth/login", {
    email, password, ...(registration ? { name } : {}),
  });

  if (!response?.ok) {
    const error = response?.status === 401 ? "credentials" : response?.status === 409 ? "exists"
      : response?.status === 422 ? "invalid" : response?.status === 503 ? "email" : "unavailable";
    redirect(page + (registration ? "&" : "?") + "error=" + error);
  }

  const { access_token, verification_token, expires_in } = await response.json();
  const jar = await cookies();
  if (verification_token) {
    jar.delete(sessionCookie);
    jar.set(verificationCookie, verification_token, cookieOptions(expires_in));
    redirect(verificationPage + "&notice=sent");
  }
  jar.delete(verificationCookie);
  jar.set(sessionCookie, access_token, cookieOptions(expires_in));
  redirect("/account");
}

export async function signIn(form: FormData) {
  await authenticate(form, false);
}

export async function register(form: FormData) {
  await authenticate(form, true);
}

export async function verifyEmail(form: FormData) {
  const jar = await cookies();
  const token = jar.get(verificationCookie)?.value;
  if (!token) redirect("/account?error=verificationSession");
  const response = await post("/auth/verify-email", { code: String(form.get("code") ?? "").trim() }, token);
  if (response?.status === 401) redirect("/account?error=verificationSession");
  if (!response?.ok) {
    const error = response?.status === 410 ? "expired" : response?.status === 400 || response?.status === 422
      ? "code" : "unavailable";
    redirect(verificationPage + "&error=" + error);
  }
  const { access_token, expires_in } = await response.json();
  jar.delete(verificationCookie);
  jar.set(sessionCookie, access_token, cookieOptions(expires_in));
  redirect("/account?mode=verified");
}

export async function resendCode() {
  const token = (await cookies()).get(verificationCookie)?.value;
  if (!token) redirect("/account?error=verificationSession");
  const response = await post("/auth/resend-verification", {}, token);
  if (response?.status === 401) redirect("/account?error=verificationSession");
  if (!response?.ok) {
    const error = response?.status === 429 ? "cooldown" : response?.status === 503 ? "email" : "unavailable";
    redirect(verificationPage + "&error=" + error);
  }
  redirect(verificationPage + "&notice=sent");
}

export async function signOut() {
  (await cookies()).delete(sessionCookie);
  redirect("/");
}
