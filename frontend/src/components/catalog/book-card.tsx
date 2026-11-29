import Link from "next/link";
import type { Book } from "@/lib/catalog";
import { FavoriteButton } from "@/components/library-actions";

export function BookCard({ book }: Readonly<{ book: Book }>) {
  return <article className="book-card"><Link href={`/books/${book.slug}`} className="cover" aria-label={book.title}>{book.cover_image_url ? <img src={book.cover_image_url} alt="" loading="lazy" decoding="async" /> : <span aria-hidden="true">کتاب</span>}</Link><div><p className="book-meta">{book.language === "fa" ? "دری / فارسی" : book.language === "en" ? "English" : "Other"}</p><h2><Link href={`/books/${book.slug}`}>{book.title}</Link></h2><p className="book-author">{book.authors.map(author => author.name).join("، ")}</p>{book.publication_year && <p className="book-year">{book.publication_year}</p>}<FavoriteButton slug={book.slug} /></div></article>;
}
