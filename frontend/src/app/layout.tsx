import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "کتابخانه حکیمی | Hakimi Library",
  description: "A bilingual digital library for Persian-speaking readers.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="fa" dir="rtl">
      <body>{children}</body>
    </html>
  );
}
