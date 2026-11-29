import { notFound } from "next/navigation";
import { getBook } from "@/lib/catalog";
import Link from "next/link";
import { FavoriteButton } from "@/components/library-actions";
import { Reviews } from "@/components/community/reviews";

export const dynamic = "force-dynamic";
export default async function BookDetailPage({ params }: Readonly<{ params: Promise<{ slug: string }> }>) {
  const book = await getBook((await params).slug);
  if (!book) notFound();
  return <><article className="book-detail container"><div className="detail-cover">{book.cover_image_url ? <img src={book.cover_image_url} alt="" /> : "کتاب"}</div><div><p className="eyebrow">{book.categories.map(category => category.name).join(" · ")}</p><h1>{book.title}</h1><p className="detail-author">{book.authors.map(author => author.name).join("، ")}</p><p className="detail-description">{book.description || "توضیحات این کتاب به‌زودی افزوده می‌شود."}</p><dl><div><dt>زبان</dt><dd>{book.language === "fa" ? "دری / فارسی" : book.language === "en" ? "English" : "Other"}</dd></div>{book.publication_year && <div><dt>سال انتشار</dt><dd>{book.publication_year}</dd></div>}{book.publisher && <div><dt>ناشر</dt><dd>{book.publisher}</dd></div>}{book.license_name && <div><dt>مجوز</dt><dd>{book.license_name}</dd></div>}</dl>{book.is_readable ? <Link className="button primary" href={`/read/${book.slug}`}>خواندن کتاب</Link> : <p className="access-note">این اثر در حال حاضر تنها برای مشاهدهٔ اطلاعات کتابخانه‌ای در دسترس است.</p>}<FavoriteButton slug={book.slug} /></div></article><div className="container"><Reviews slug={book.slug}/></div></>;
}
