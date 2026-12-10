import Link from "next/link";
import type { ReactNode } from "react";
import { readProfile } from "./store-api";
import "./styles.css";

export const metadata = { title: "Patrick Store", description: "Electronics, accessories and everyday essentials." };

export default async function Layout({ children }: { children: ReactNode }) {
  const profile = await readProfile();
  return (
    <html lang="en">
      <body>
        <header className="site-header">
          <nav className="topbar container" aria-label="Main navigation">
            <Link href="/" className="wordmark">Patrick <span>Store</span></Link>
            <div className="nav-links">
              <Link className="shop-link" href="/#catalog">Shop</Link>
              <Link className="profile-link" href="/account">
                <span className={profile ? "avatar" : "profile-icon"} aria-hidden="true">{profile?.name[0].toUpperCase()}</span>
                {profile ? "My profile" : "Sign in"}
              </Link>
            </div>
          </nav>
        </header>
        {children}
        <footer className="site-footer">
          <div className="container"><Link href="/" className="wordmark">Patrick <span>Store</span></Link><Link href="/#catalog">Shop the catalog</Link></div>
        </footer>
      </body>
    </html>
  );
}
