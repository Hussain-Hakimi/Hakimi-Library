"use client";

import Link from "next/link";
import { labels } from "@/i18n/content";
import { useLocale } from "@/i18n/locale-context";

export default function HomePage() {
  const locale = useLocale();
  const copy = labels[locale];
  const values = [[copy.valueOneTitle, copy.valueOneText], [copy.valueTwoTitle, copy.valueTwoText], [copy.valueThreeTitle, copy.valueThreeText]];
  return (
    <><section className="hero"><div className="container hero-grid"><div className="hero-copy"><p className="eyebrow">{copy.heroEyebrow}</p><h1>{copy.heroTitle}</h1><p className="hero-text">{copy.heroText}</p><div className="hero-actions"><Link className="button primary" href="/books">{copy.browse}</Link><Link className="button secondary" href="/about">{copy.learnMore}</Link></div></div><div className="hero-art" aria-hidden="true"><div className="book book-back"/><div className="book book-middle"/><div className="book book-front"><span>{copy.brand}</span></div></div></div></section>
    <section className="values container"><p className="eyebrow">{copy.brand}</p><h2>{localeTitle(locale)}</h2><div className="value-grid">{values.map(([title, text], index) => <article key={title} className="value-card"><span>{String(index + 1).padStart(2, "0")}</span><h3>{title}</h3><p>{text}</p></article>)}</div></section></>
  );
}

function localeTitle(locale: "fa" | "en") { return locale === "fa" ? "جایی آرام برای جست‌وجو و خواندن" : "A calm place to discover and read"; }
