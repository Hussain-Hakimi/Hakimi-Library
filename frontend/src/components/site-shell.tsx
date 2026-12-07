"use client";

import Link from "next/link";
import { useEffect, useState, useSyncExternalStore } from "react";
import type { ReactNode } from "react";
import { labels, type Locale } from "@/i18n/content";
import { LocaleContext } from "@/i18n/locale-context";

const LOCALE_KEY = "hakimi-library-locale";
const LOCALE_CHANGE_EVENT = "hakimi-library-locale-change";
const THEME_KEY = "bargdanesh-theme";
const THEME_CHANGE_EVENT = "bargdanesh-theme-change";

type Theme = "light" | "dark";

function getStoredLocale(): Locale {
  const stored = window.localStorage.getItem(LOCALE_KEY);
  return stored === "en" ? "en" : "fa";
}

function getServerLocale(): Locale {
  return "fa";
}

function getStoredTheme(): Theme {
  return window.localStorage.getItem(THEME_KEY) === "dark" ? "dark" : "light";
}

function getServerTheme(): Theme {
  return "light";
}

function subscribeToLocale(onChange: () => void) {
  window.addEventListener(LOCALE_CHANGE_EVENT, onChange);
  window.addEventListener("storage", onChange);
  return () => {
    window.removeEventListener(LOCALE_CHANGE_EVENT, onChange);
    window.removeEventListener("storage", onChange);
  };
}

function subscribeToTheme(onChange: () => void) {
  window.addEventListener(THEME_CHANGE_EVENT, onChange);
  window.addEventListener("storage", onChange);
  return () => {
    window.removeEventListener(THEME_CHANGE_EVENT, onChange);
    window.removeEventListener("storage", onChange);
  };
}

export function SiteShell({ children }: Readonly<{ children: ReactNode }>) {
  const locale = useSyncExternalStore(
    subscribeToLocale,
    getStoredLocale,
    getServerLocale,
  );
  const theme = useSyncExternalStore(
    subscribeToTheme,
    getStoredTheme,
    getServerTheme,
  );
  const [open, setOpen] = useState(false);
  const copy = labels[locale];
  const direction = locale === "fa" ? "rtl" : "ltr";

  useEffect(() => {
    document.documentElement.lang = locale;
    document.documentElement.dir = direction;
  }, [locale, direction]);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
  }, [theme]);

  const toggleLocale = () => {
    const next = locale === "fa" ? "en" : "fa";
    window.localStorage.setItem(LOCALE_KEY, next);
    window.dispatchEvent(new Event(LOCALE_CHANGE_EVENT));
  };

  const toggleTheme = () => {
    const next = theme === "light" ? "dark" : "light";
    window.localStorage.setItem(THEME_KEY, next);
    window.dispatchEvent(new Event(THEME_CHANGE_EVENT));
  };

  const links = [
    ["/", copy.navigation.home],
    ["/books", copy.navigation.catalog],
    ["/categories", copy.navigation.categories],
    ["/articles", locale === "fa" ? "مقالات" : "Articles"],
    ["/about", copy.navigation.about],
    ["/contact", copy.navigation.contact],
  ] as const;

  return (
    <LocaleContext.Provider value={locale}><div className="site-shell" dir={direction}>
      <a className="skip-link" href="#main-content">{locale === "fa" ? "رفتن به محتوای اصلی" : "Skip to main content"}</a>
      <header className="site-header">
        <div className="container nav-wrap">
          <Link className="brand" href="/" onClick={() => setOpen(false)}>
            <span><strong>{copy.brand}</strong><small>{copy.tagline}</small></span>
          </Link>
          <nav className="desktop-nav" aria-label="Primary navigation">
            {links.map(([href, label]) => <Link key={href} href={href}>{label}</Link>)}
          </nav>
          <div className="nav-actions">
            <button className="language-button" type="button" onClick={toggleLocale}>{copy.languageName}</button>
            <button className="theme-button" type="button" onClick={toggleTheme} aria-label={theme === "light" ? copy.darkMode : copy.lightMode}>{theme === "light" ? copy.darkMode : copy.lightMode}</button>
            <Link className="account-link" href="/account">{copy.account}</Link>
            <button className="menu-button" type="button" aria-label={open ? copy.close : copy.menu} aria-expanded={open} onClick={() => setOpen(!open)}>
              <span /><span /><span />
            </button>
          </div>
        </div>
        {open && <nav className="mobile-nav container" aria-label="Mobile navigation">
          {links.map(([href, label]) => <Link key={href} href={href} onClick={() => setOpen(false)}>{label}</Link>)}
          <Link href="/account" onClick={() => setOpen(false)}>{copy.account}</Link>
          <button className="theme-button" type="button" onClick={toggleTheme}>{theme === "light" ? copy.darkMode : copy.lightMode}</button>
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
