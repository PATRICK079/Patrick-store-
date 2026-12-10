"use client";

import Link from "next/link";
import { useRef, type ReactNode } from "react";

export function RegistrationForm({ action, children }: {
  action: (form: FormData) => Promise<void>;
  children: ReactNode;
}) {
  const dialogRef = useRef<HTMLDialogElement>(null);
  const formRef = useRef<HTMLFormElement>(null);
  const confirmed = useRef(false);

  return (
    <>
      <form ref={formRef} action={action} className="account-form" onSubmit={(event) => {
        if (confirmed.current) return;
        event.preventDefault();
        dialogRef.current?.showModal();
      }}>
        {children}
      </form>
      <dialog ref={dialogRef} className="prototype-notice" aria-labelledby="prototype-title" aria-describedby="prototype-description">
        <h2 id="prototype-title">This store is a prototype</h2>
        <p id="prototype-description">Verification emails may only reach the developer’s test address. You can browse the catalog as a guest.</p>
        <div className="prototype-actions">
          <Link className="button" href="/#catalog">Continue as guest</Link>
          <button type="button" onClick={() => {
            dialogRef.current?.close();
            confirmed.current = true;
            try {
              formRef.current?.requestSubmit();
            } finally {
              confirmed.current = false;
            }
          }}>Try signing up</button>
        </div>
      </dialog>
    </>
  );
}
