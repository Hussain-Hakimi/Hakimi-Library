import type { Metadata } from "next";
import { SiteShell } from "@/components/site-shell";
import "./globals.css";

export const metadata: Metadata = {
  title: "کتابخانه حکیمی | Hakimi Library",
  description: "A bilingual digital library for Persian-speaking readers.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="fa" dir="rtl">
      <body><SiteShell>{children}</SiteShell></body>
    </html>
  );
}
