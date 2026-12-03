"use client";

import Link from "next/link";
import type { ReactNode } from "react";
import { usePathname } from "next/navigation";
import { useLocale } from "@/i18n/locale-context";

type PublicPageProps = { eyebrow: string; title: string; intro: string; children: ReactNode };

export function PublicPage({ eyebrow, title, intro, children }: Readonly<PublicPageProps>) {
  const english = pageCopy[usePathname()];
  const isEnglish = useLocale() === "en";
  const copy = isEnglish && english ? english : { eyebrow, title, intro };
  return <section className="public-page container"><p className="eyebrow">{copy.eyebrow}</p><h1>{copy.title}</h1><p className="page-intro">{copy.intro}</p><div className="prose">{isEnglish && english ? <><h2>{english.heading}</h2><p>{english.body}</p></> : children}</div><Link className="text-link" href="/">{isEnglish ? "← Return to home" : "← بازگشت به صفحهٔ اصلی"}</Link></section>;
}

const pageCopy: Record<string, { eyebrow: string; title: string; intro: string; heading: string; body: string }> = {
  "/about": { eyebrow: "About us", title: "Expanding access to knowledge", intro: "Hakimi Library is a bilingual place to discover, read, and preserve meaningful books.", heading: "Our purpose", body: "We make Persian and Dari reading resources easier to find, more respectful of rights, and more dependable for every reader." },
  "/contact": { eyebrow: "Contact", title: "Start a conversation", intro: "Reach us with a book suggestion, rights question, or feedback about the library.", heading: "Suggestions and feedback", body: "The contact system will be available in a future release. Official contact details will be published here." },
  "/privacy": { eyebrow: "Privacy", title: "Your privacy matters", intro: "We collect only information needed to provide and improve the library service.", heading: "Account information", body: "Account data is used for authentication, security, and personal features such as favourites and reading progress." },
  "/terms": { eyebrow: "Terms of service", title: "Responsible library use", intro: "Access to books depends on the work's rights status and applicable law.", heading: "Copyright", body: "Reading and download access is offered only after rights approval. Access to a work never grants permission to redistribute it." },
};
