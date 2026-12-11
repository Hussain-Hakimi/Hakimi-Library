"use client";
import Link from "next/link";
import type { Book } from "@/lib/catalog";
import { FavoriteButton } from "@/components/library-actions";
import { useLocale } from "@/i18n/locale-context";

export function BookCard({ book }: Readonly<{ book: Book }>) {
  const en = useLocale() === "en";
  const displayTitle = en ? (book.title_en || book.title) : (book.title_fa || book.title);
  const displayAuthors = book.authors.map(author => en ? (author.name_en || author.name) : (author.name_fa || author.name));
  return <article className="book-card"><Link href={`/books/${book.slug}`} className="cover" aria-label={displayTitle}>{book.cover_image_url ? <img src={book.cover_image_url} alt="" loading="lazy" decoding="async" /> : <span aria-hidden="true">{en ? "Book" : "کتاب"}</span>}</Link><div><p className="book-meta">{book.language === "fa" ? (en ? "Persian / Dari" : "دری / فارسی") : book.language === "en" ? "English" : book.language === "ar" ? (en ? "Arabic" : "عربی") : book.language === "multi" ? (en ? "Multilingual" : "چندزبانه") : (en ? "Other" : "سایر")}</p><h2><Link href={`/books/${book.slug}`}>{displayTitle}</Link></h2><p className="book-author">{displayAuthors.join(en ? ", " : "، ")}</p>{book.publication_year && <p className="book-year">{book.publication_year}</p>}<FavoriteButton slug={book.slug} /></div></article>;
}
