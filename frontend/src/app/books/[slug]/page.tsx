import { notFound } from "next/navigation";
import { cookies } from "next/headers";
import { categoryLabel } from "@/i18n/category-label";
import { getBook } from "@/lib/catalog";
import Link from "next/link";
import { FavoriteButton } from "@/components/library-actions";
import { Reviews } from "@/components/community/reviews";
import { BookDownloadButton } from "@/components/book-download-button";

export const dynamic = "force-dynamic";
export default async function BookDetailPage({ params }: Readonly<{ params: Promise<{ slug: string }> }>) {
  const book = await getBook((await params).slug);
  if (!book) notFound();
  const en = (await cookies()).get("hakimi-library-locale")?.value === "en";
  const categoryName = (category: { name: string; name_en?: string; name_fa?: string }) => categoryLabel(category, en ? "en" : "fa");
  const displayTitle = en ? (book.title_en || book.title) : (book.title_fa || book.title);
  const displayAuthors = book.authors.map(author => en ? (author.name_en || author.name) : (author.name_fa || author.name));
  return <>
    <article className="book-detail container">
      <div className="detail-cover">{book.cover_image_url ? <img src={book.cover_image_url} alt="" /> : (en ? "Book" : "کتاب")}</div>
      <div>
        <p className="eyebrow">{book.categories.map(categoryName).join(" · ")}</p>
        <h1>{displayTitle}</h1>
        <p className="detail-author">{displayAuthors.join(en ? ", " : "، ")}</p>
        <p className="detail-description">{book.short_description || book.description || (en ? "A description for this book will be added soon." : "توضیحات این کتاب به‌زودی افزوده می‌شود.")}</p>
        <dl>
          <div><dt>{en ? "Language" : "زبان"}</dt><dd>{book.language === "fa" ? (en ? "Persian / Dari" : "دری / فارسی") : book.language === "en" ? "English" : book.language === "ar" ? (en ? "Arabic" : "عربی") : book.language === "multi" ? (en ? "Multilingual" : "چندزبانه") : (en ? "Other" : "سایر")}</dd></div>
          {book.publication_year && <div><dt>{en ? "Publication year" : "سال انتشار"}</dt><dd>{book.publication_year}</dd></div>}
          {book.publisher && <div><dt>{en ? "Publisher" : "ناشر"}</dt><dd>{book.publisher}</dd></div>}
          {book.edition && <div><dt>{en ? "Edition" : "ویرایش"}</dt><dd>{book.edition}</dd></div>}
          {book.page_count && <div><dt>{en ? "Pages" : "تعداد صفحات"}</dt><dd>{book.page_count}</dd></div>}
          {book.isbn13 && <div><dt>ISBN-13</dt><dd>{book.isbn13}</dd></div>}
          {book.isbn10 && <div><dt>ISBN-10</dt><dd>{book.isbn10}</dd></div>}
          {book.original_title && <div><dt>{en ? "Original title" : "عنوان اصلی"}</dt><dd>{book.original_title}</dd></div>}
          {book.original_language && <div><dt>{en ? "Original language" : "زبان اصلی"}</dt><dd>{book.original_language}</dd></div>}
          {book.license_name && <div><dt>{en ? "License" : "مجوز"}</dt><dd>{book.license_name}</dd></div>}
        </dl>
        {book.is_readable ? <Link className="button primary" href={`/read/${book.slug}`}>{en ? "Read book" : "خواندن کتاب"}</Link> : <p className="access-note">{en ? "This work is currently available for catalog information only." : "این اثر در حال حاضر تنها برای مشاهدهٔ اطلاعات کتابخانه‌ای در دسترس است."}</p>}
        {book.is_downloadable && <BookDownloadButton slug={book.slug} />}
        <FavoriteButton slug={book.slug} />
      </div>
    </article>
    <div className="container"><Reviews slug={book.slug} /></div>
  </>;
}
