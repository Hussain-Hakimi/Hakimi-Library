import type { Metadata } from "next";
import { cookies } from "next/headers";
import type { ReactNode } from "react";
import { SiteShell } from "@/components/site-shell";
import "./globals.css";

function getSiteUrl(): string {
  const configuredUrl = process.env.NEXT_PUBLIC_SITE_URL;
  if (configuredUrl) return configuredUrl;
  if (process.env.NODE_ENV === "production") {
    throw new Error("NEXT_PUBLIC_SITE_URL is required in production.");
  }
  return "http://localhost:3000";
}

export const metadata: Metadata = {
  title: "برگ دانش | BargDanesh",
  description: "Each leaf, a world of knowledge. A bilingual library and knowledge platform.",
  metadataBase: new URL(getSiteUrl()),
  alternates: { canonical: "/" },
  robots: { index: true, follow: true },
};

export default async function RootLayout({ children }: Readonly<{ children: ReactNode }>) {
  const localeCookie = (await cookies()).get("hakimi-library-locale")?.value;
  const locale = localeCookie === "en" ? "en" : "fa";
  return (
    <html lang={locale} dir={locale === "fa" ? "rtl" : "ltr"}>
      <body><SiteShell initialLocale={locale}>{children}</SiteShell></body>
    </html>
  );
}
