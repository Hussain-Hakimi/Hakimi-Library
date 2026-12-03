"use client";

import Link from "next/link";
import { useEffect, useState, useSyncExternalStore } from "react";
import type { ReactNode } from "react";
import { labels, type Locale } from "@/i18n/content";
import { LocaleContext } from "@/i18n/locale-context";

const LOCALE_KEY = "hakimi-library-locale";
const LOCALE_CHANGE_EVENT = "hakimi-library-locale-change";

function getStoredLocale(): Locale {
  const stored = window.localStorage.getItem(LOCALE_KEY);
  return stored === "en" ? "en" : "fa";
}

function getServerLocale(): Locale {
  return "fa";
}

function subscribeToLocale(onChange: () => void) {
  window.addEventListener(LOCALE_CHANGE_EVENT, onChange);
  window.addEventListener("storage", onChange);
  return () => {
    window.removeEventListener(LOCALE_CHANGE_EVENT, onChange);
    window.removeEventListener("storage", onChange);
  };
}

export function SiteShell({ children }: Readonly<{ children: ReactNode }>) {
  const locale = useSyncExternalStore(
    subscribeToLocale,
    getStoredLocale,
    getServerLocale,
  );
  const [open, setOpen] = useState(false);
  const copy = labels[locale];
  const direction = locale === "fa" ? "rtl" : "ltr";

  useEffect(() => {
    document.documentElement.lang = locale;
    document.documentElement.dir = direction;
  }, [locale, direction]);

  const toggleLocale = () => {
    const next = locale === "fa" ? "en" : "fa";
    window.localStorage.setItem(LOCALE_KEY, next);
    window.dispatchEvent(new Event(LOCALE_CHANGE_EVENT));
  };

  const links = [
    ["/", copy.navigation.home],
    ["/books", copy.navigation.catalog],
    ["/categories", copy.navigation.categories],
    ["/about", copy.navigation.about],
    ["/contact", copy.navigation.contact],
  ] as const;

  return (
    <LocaleContext.Provider value={locale}><div className="site-shell" dir={direction}>
      <a className="skip-link" href="#main-content">{locale === "fa" ? "رفتن به محتوای اصلی" : "Skip to main content"}</a>
      <header className="site-header">
        <div className="container nav-wrap">
          <Link className="brand" href="/" onClick={() => setOpen(false)}>
            <span className="brand-mark" aria-hidden="true">ح</span>
            <span><strong>{copy.brand}</strong><small>{copy.tagline}</small></span>
          </Link>
          <nav className="desktop-nav" aria-label="Primary navigation">
            {links.map(([href, label]) => <Link key={href} href={href}>{label}</Link>)}
          </nav>
          <div className="nav-actions">
            <button className="language-button" type="button" onClick={toggleLocale}>{copy.languageName}</button>
            <Link className="account-link" href="/account">{copy.account}</Link>
            <button className="menu-button" type="button" aria-label={open ? copy.close : copy.menu} aria-expanded={open} onClick={() => setOpen(!open)}>
              <span /><span /><span />
            </button>
          </div>
        </div>
        {open && <nav className="mobile-nav container" aria-label="Mobile navigation">
          {links.map(([href, label]) => <Link key={href} href={href} onClick={() => setOpen(false)}>{label}</Link>)}
          <Link href="/account" onClick={() => setOpen(false)}>{copy.account}</Link>
        </nav>}
      </header>
      <main id="main-content">{children}</main>
      <footer className="site-footer">
        <div className="container footer-grid">
          <div><p className="footer-brand">{copy.brand}</p><p>{copy.footerText}</p></div>
          <div className="footer-links"><Link href="/about">{copy.navigation.about}</Link><Link href="/contact">{copy.navigation.contact}</Link><Link href="/privacy">{copy.privacy}</Link><Link href="/terms">{copy.terms}</Link></div>
        </div>
        <div className="container footer-bottom">{copy.copyright}</div>
      </footer>
    </div></LocaleContext.Provider>
  );
}
