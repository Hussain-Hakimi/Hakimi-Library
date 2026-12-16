"use client";

import Link from "next/link";
import Image from "next/image";
import { useEffect, useState, useSyncExternalStore } from "react";
import { createPortal } from "react-dom";
import type { ReactNode } from "react";
import { usePathname, useRouter } from "next/navigation";
import { labels, type Locale } from "@/i18n/content";
import { LocaleContext } from "@/i18n/locale-context";
import { api, AUTH_STATE_CHANGE_EVENT, currentUser, notifyAuthStateChanged, type User } from "@/lib/auth";

const LOCALE_KEY = "hakimi-library-locale";
const LOCALE_CHANGE_EVENT = "hakimi-library-locale-change";
const THEME_KEY = "bargdanesh-theme";
const THEME_CHANGE_EVENT = "bargdanesh-theme-change";

type Theme = "light" | "dark";

function isNavigationActive(pathname: string, href: string) {
  if (href === "/") return pathname === "/";
  return pathname === href || pathname.startsWith(`${href}/`);
}

function getStoredLocale(): Locale {
  return window.localStorage.getItem(LOCALE_KEY) === "en" ? "en" : "fa";
}
function getStoredTheme(): Theme {
  return window.localStorage.getItem(THEME_KEY) === "dark" ? "dark" : "light";
}
function getServerTheme(): Theme { return "light"; }

function subscribe(eventName: string, onChange: () => void) {
  window.addEventListener(eventName, onChange);
  window.addEventListener("storage", onChange);
  return () => {
    window.removeEventListener(eventName, onChange);
    window.removeEventListener("storage", onChange);
  };
}

export function SiteShell({ children, initialLocale = "fa" }: Readonly<{ children: ReactNode; initialLocale?: Locale }>) {
  const pathname = usePathname();
  const router = useRouter();
  const locale = useSyncExternalStore(
    (onChange) => subscribe(LOCALE_CHANGE_EVENT, onChange),
    getStoredLocale,
    () => initialLocale,
  );
  const theme = useSyncExternalStore(
    (onChange) => subscribe(THEME_CHANGE_EVENT, onChange),
    getStoredTheme,
    getServerTheme,
  );
  const [open, setOpen] = useState(false);
  const [signedInUser, setSignedInUser] = useState<User | null>(null);
  const [accountError, setAccountError] = useState("");
  const copy = labels[locale];
  const fa = locale === "fa";
  const direction = fa ? "rtl" : "ltr";

  useEffect(() => {
    let active = true;
    const refreshUser = () => {
      currentUser()
        .then((user) => { if (active) setSignedInUser(user); })
        .catch(() => { if (active) setSignedInUser(null); });
    };
    refreshUser();
    window.addEventListener(AUTH_STATE_CHANGE_EVENT, refreshUser);
    return () => {
      active = false;
      window.removeEventListener(AUTH_STATE_CHANGE_EVENT, refreshUser);
    };
  }, []);

  const canAccessAdmin = Boolean(signedInUser && ["super_admin", "admin", "editor"].includes(signedInUser.role));
  const accountName = signedInUser?.first_name || signedInUser?.username || (fa ? "حساب من" : "My account");
  const accountInitial = (accountName.trim()[0] || "B").toLocaleUpperCase();

  useEffect(() => {
    document.documentElement.lang = locale;
    document.documentElement.dir = direction;
    document.documentElement.dataset.theme = theme;
    const localeCookie = document.cookie.split("; ").find((item) => item.startsWith(LOCALE_KEY + "="))?.split("=")[1];
    if (localeCookie !== locale) {
      document.cookie = LOCALE_KEY + "=" + locale + "; Path=/; Max-Age=31536000; SameSite=Lax";
      router.refresh();
    }
  }, [locale, direction, theme, router]);

  useEffect(() => {
    if (!open) return;
    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    const closeOnEscape = (event: KeyboardEvent) => {
      if (event.key === "Escape") setOpen(false);
    };
    window.addEventListener("keydown", closeOnEscape);
    return () => {
      document.body.style.overflow = previousOverflow;
      window.removeEventListener("keydown", closeOnEscape);
    };
  }, [open]);

  const toggleLocale = (next: Locale) => {
    if (next === locale) return;
    window.localStorage.setItem(LOCALE_KEY, next);
    document.cookie = LOCALE_KEY + "=" + next + "; Path=/; Max-Age=31536000; SameSite=Lax";
    window.dispatchEvent(new Event(LOCALE_CHANGE_EVENT));
    router.refresh();
  };
  const toggleTheme = () => {
    const next = theme === "light" ? "dark" : "light";
    window.localStorage.setItem(THEME_KEY, next);
    window.dispatchEvent(new Event(THEME_CHANGE_EVENT));
  };

  async function signOut() {
    setAccountError("");
    try {
      await api("/auth/logout/", { method: "POST" });
      setSignedInUser(null);
      notifyAuthStateChanged();
      setOpen(false);
      router.replace("/");
      router.refresh();
    } catch (reason) {
      setAccountError(reason instanceof Error ? reason.message : (fa ? "خروج از حساب انجام نشد." : "Could not sign out."));
    }
  }

  const links = [
    { href: "/", label: fa ? "خانه" : "Home" },
    { href: "/books", label: fa ? "کتابخانه" : "Library" },
    { href: "/articles", label: fa ? "مقالات" : "Articles" },
    { href: "/categories", label: copy.navigation.categories },
    { href: "/about", label: copy.navigation.about },
  ];
  const mobileItems = [
    { href: "/", label: fa ? "خانه" : "Home", icon: "⌂" },
    { href: "/books", label: fa ? "کتابخانه" : "Library", icon: "▤" },
    { href: "/categories", label: fa ? "دسته‌ها" : "Categories", icon: "◈" },
    { href: "/articles", label: fa ? "مقالات" : "Articles", icon: "✦" },
  ];

  return (
    <LocaleContext.Provider value={locale}>
      <div className="site-shell" dir={direction}>
        <a className="skip-link" href="#main-content">{fa ? "رفتن به محتوای اصلی" : "Skip to main content"}</a>
        <header className="bd-header">
          <div className="bd-header-inner">
            <Link className="bd-brand" href="/" aria-label="BargDanesh home">
              <Image src="/branding/bargdanesh_logo_circular_cutout.png" alt="" width={100} height={100} />
              <span><strong>{copy.brand}</strong><small>{copy.tagline}</small></span>
            </Link>
            <nav className="bd-desktop-nav" aria-label="Primary navigation">
              {links.map((link) => <Link href={link.href} key={link.href} aria-current={isNavigationActive(pathname, link.href) ? "page" : undefined}>{link.label}</Link>)}
              {canAccessAdmin && <Link href="/admin" aria-current={isNavigationActive(pathname, "/admin") ? "page" : undefined}>{fa ? "داشبورد مدیریت" : "Admin dashboard"}</Link>}
            </nav>
            <div className="bd-header-actions">
              <div className="bd-locale-switch" role="group" aria-label={fa ? "زبان" : "Language"}>
                <button type="button" onClick={() => toggleLocale("fa")} aria-pressed={fa}>FA</button>
                <button type="button" onClick={() => toggleLocale("en")} aria-pressed={!fa}>EN</button>
              </div>
              <button className="bd-theme-toggle" type="button" onClick={toggleTheme} aria-label={theme === "light" ? copy.darkMode : copy.lightMode} aria-pressed={theme === "dark"}>{theme === "light" ? "☾" : "☀"}</button>
              {signedInUser ? (
                <>
                  <details className="bd-account-menu">
                    <summary aria-label={fa ? "گزینه‌های حساب" : "Account options"}>
                      <span className="bd-account-avatar" aria-hidden="true">{accountInitial}</span>
                      <span className="bd-account-name">{accountName}</span>
                      <span className="bd-account-chevron" aria-hidden="true">⌄</span>
                    </summary>
                    <div className="bd-account-dropdown">
                      <div className="bd-account-identity">
                        <strong>{accountName}</strong>
                        <small>{signedInUser.email || signedInUser.username}</small>
                      </div>
                      <Link href="/account">{fa ? "نمایهٔ من" : "My profile"}</Link>
                      <Link href="/library">{fa ? "کتابخانهٔ من" : "My library"}</Link>
                      {canAccessAdmin && <Link href="/admin">{fa ? "داشبورد مدیریت" : "Admin dashboard"}</Link>}
                      {accountError && <p role="alert">{accountError}</p>}
                      <button type="button" onClick={signOut}>{fa ? "خروج از حساب" : "Sign out"}</button>
                    </div>
                  </details>
                  <Link className="bd-join-link" href="/library">{fa ? "کتابخانهٔ من" : "My Library"}</Link>
                </>
              ) : (
                <>
                  <Link className="bd-signin-link" href="/login">{fa ? "ورود" : "Sign in"}</Link>
                  <Link className="bd-join-link" href="/register?next=%2Flibrary">{fa ? "عضویت" : "Join Library"}</Link>
                </>
              )}
              <button className="bd-menu-toggle" type="button" aria-label={open ? (fa ? "بستن منو" : "Close menu") : (fa ? "باز کردن منو" : "Open menu")} aria-expanded={open} aria-controls="bd-mobile-drawer" onClick={() => setOpen((value) => !value)}>{open ? "×" : "☰"}</button>
            </div>
          </div>
        </header>
        {open && createPortal(
          <div className="bd-drawer-backdrop" onClick={() => setOpen(false)}>
            <aside id="bd-mobile-drawer" className="bd-drawer" role="dialog" aria-modal="true" aria-label={fa ? "منوی اصلی" : "Main menu"} onClick={(event) => event.stopPropagation()}>
              <div className="bd-drawer-heading">
                <div className="bd-brand"><Image src="/branding/bargdanesh_logo_circular_cutout.png" alt="" width={100} height={100} /><span><strong>{fa ? "برگ دانش" : "BargDanesh"}</strong><small>{fa ? "BargDanesh" : "Each leaf, a world of knowledge"}</small></span></div>
                <button type="button" className="bd-drawer-close" onClick={() => setOpen(false)} aria-label={fa ? "بستن منو" : "Close menu"}>×</button>
              </div>
              <nav className="bd-drawer-nav" aria-label="Mobile navigation">
                <Link href="/" onClick={() => setOpen(false)}>{fa ? "خانه" : "Home"}</Link>
                {links.map((link) => <Link href={link.href} key={link.href} onClick={() => setOpen(false)}>{link.label}</Link>)}
              </nav>
              {signedInUser ? (
                <div className="bd-drawer-account">
                  <div className="bd-drawer-account-identity">
                    <span className="bd-account-avatar" aria-hidden="true">{accountInitial}</span>
                    <span><strong>{accountName}</strong><small>{signedInUser.email || signedInUser.username}</small></span>
                  </div>
                  <Link href="/account" onClick={() => setOpen(false)}>{fa ? "نمایهٔ من" : "My profile"}</Link>
                  <Link href="/library" onClick={() => setOpen(false)}>{fa ? "کتابخانهٔ من" : "My library"}</Link>
                  {canAccessAdmin && <Link href="/admin" aria-current={isNavigationActive(pathname, "/admin") ? "page" : undefined} onClick={() => setOpen(false)}>{fa ? "داشبورد مدیریت" : "Admin dashboard"}</Link>}
                  {accountError && <p role="alert">{accountError}</p>}
                  <button type="button" onClick={signOut}>{fa ? "خروج از حساب" : "Sign out"}</button>
                </div>
              ) : (
                <div className="bd-drawer-account">
                  <Link href="/login" onClick={() => setOpen(false)}>{fa ? "ورود به حساب" : "Sign in"}</Link>
                  <Link href="/register?next=%2Flibrary" onClick={() => setOpen(false)}>{fa ? "عضویت در کتابخانه" : "Join Library"}</Link>
                </div>
              )}
              <div className="bd-drawer-settings">
                <p>{fa ? "تنظیمات" : "SETTINGS"}</p>
                <div className="bd-drawer-languages"><button type="button" onClick={() => toggleLocale("fa")} aria-pressed={fa}>FA — Persian</button><button type="button" onClick={() => toggleLocale("en")} aria-pressed={!fa}>EN — English</button></div>
                <button type="button" className="bd-drawer-theme" onClick={toggleTheme}>{theme === "light" ? copy.darkMode : copy.lightMode}</button>
              </div>
            </aside>
          </div>,
          document.body,
        )}
        <div id="main-content">{children}</div>
        <nav className="bd-bottom-nav" aria-label={fa ? "پیمایش موبایل" : "Mobile bottom navigation"}>
          {mobileItems.map((item) => <Link href={item.href} key={item.href} aria-current={isNavigationActive(pathname, item.href) ? "page" : undefined}>
            <span aria-hidden="true">{item.icon}</span><small>{item.label}</small>
          </Link>)}
          <button type="button" onClick={() => setOpen(true)} aria-label={fa ? "باز کردن منو" : "Open menu"}><span aria-hidden="true">☰</span><small>{fa ? "منو" : "Menu"}</small></button>
        </nav>
      </div>
    </LocaleContext.Provider>
  );
}
