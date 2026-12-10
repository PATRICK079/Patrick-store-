import Link from "next/link";
import { readProfile } from "../store-api";
import { register, resendCode, signIn, signOut, verifyEmail } from "./actions";
import { RegistrationForm } from "./prototype-notice";

const errors: Record<string, string> = {
  credentials: "Email or password is incorrect.",
  exists: "An account already exists for this email. Try signing in.",
  invalid: "Check your details and try again.",
  email: "We couldn’t send a verification email. Try again shortly.",
  code: "Enter the six-digit code from your email.",
  expired: "This code has expired or has been tried too many times. Request a new code.",
  cooldown: "Wait one minute before requesting another code.",
  verificationSession: "Sign in to continue verifying your email.",
  unavailable: "Account services are temporarily unavailable. Try again shortly.",
};

export default async function Account({
  searchParams,
}: {
  searchParams: Promise<{ mode?: string; error?: string; notice?: string }>;
}) {
  const [{ mode, error, notice }, profile] = await Promise.all([searchParams, readProfile()]);
  const registration = mode === "register";
  const message = error && Object.hasOwn(errors, error) ? errors[error] : null;
  const accountFields = (
    <>
      {registration && <label>Name<input name="name" autoComplete="name" required maxLength={100} /></label>}
      <label>Email address<input name="email" type="email" autoComplete="email" required maxLength={254} /></label>
      <label>Password<input name="password" type="password" autoComplete={registration ? "new-password" : "current-password"} required minLength={registration ? 12 : undefined} maxLength={128} /></label>
      {registration && <p className="password-hint">Use at least 12 characters.</p>}
      <button className="button" type="submit">{registration ? "Create account" : "Sign in"}</button>
    </>
  );

  return (
    <main className="account-shell">
      <Link className="back-link" href="/">← Back to shop</Link>
      <section className="account-panel">
        {profile && mode === "verified" ? (
          <>
            <h1>Email verified</h1>
            <p className="verification-intro">Your account is ready. You’re signed in to Patrick Store.</p>
            <Link className="button verification-continue" href="/">Continue shopping</Link>
          </>
        ) : profile ? (
          <>
            <span className="avatar account-avatar" aria-hidden="true">{profile.name[0].toUpperCase()}</span>
            <h1>Your profile</h1>
            <p className="account-name">{profile.name}</p>
            <p>{profile.email}</p>
            <form action={signOut}><button className="button" type="submit">Sign out</button></form>
          </>
        ) : mode === "verify" ? (
          <>
            <h1>Check your email</h1>
            <p className="verification-intro">Enter the six-digit code to finish setting up your Patrick Store account.</p>
            {notice === "sent" && <p className="verification-status" role="status">Verification code sent. It expires in 10 minutes.</p>}
            {message && <p className="form-error" role="alert">{message}</p>}
            <form action={verifyEmail} className="account-form">
              <label>Verification code
                <input className="verification-code" name="code" type="text" autoComplete="one-time-code"
                  inputMode="numeric" pattern="[0-9]{6}" maxLength={6} required />
              </label>
              <button className="button" type="submit">Verify email</button>
            </form>
            <form action={resendCode}>
              <button className="resend-code" type="submit">Resend code</button>
            </form>
          </>
        ) : (
          <>
            <h1>{registration ? "Create an account" : "Sign in"}</h1>
            {message && <p className="form-error" role="alert">{message}</p>}
            {registration ? <RegistrationForm action={register}>{accountFields}</RegistrationForm>
              : <form action={signIn} className="account-form">{accountFields}</form>}
            <p>{registration ? "Already have an account? " : "New to Patrick Store? "}
              <Link href={registration ? "/account" : "/account?mode=register"}>{registration ? "Sign in" : "Create an account"}</Link>
            </p>
          </>
        )}
        {!profile && <p className="guest-option"><Link href="/#catalog">Continue as guest</Link></p>}
      </section>
    </main>
  );
}
