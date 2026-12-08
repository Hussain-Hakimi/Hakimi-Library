"use client";

import Link from "next/link";
import { useLocale } from "@/i18n/locale-context";
import type { Category } from "@/lib/catalog";

export function CategoriesPage({ categories }: { categories: Category[] }) {
  const locale = useLocale();
  const fa = locale === "fa";

  return (
    <section className="categories-page container" dir={fa ? "rtl" : "ltr"}>
      <p className="eyebrow">{fa ? "مرور موضوعی" : "EXPLORE BY SUBJECT"}</p>
      <h1>{fa ? "دسته‌بندی‌ها" : "Categories"}</h1>
      {categories.length ? (
        <div className="category-grid">
          {categories.map((category) => (
            <Link key={category.slug} href={`/books?category=${encodeURIComponent(category.slug)}`}>
              <span>{category.book_count ?? 0} {fa ? "کتاب" : "books"}</span>
              <h2>{fa ? category.name_fa || category.name : category.name_en || category.name}</h2>
              {category.description && <p>{category.description}</p>}
            </Link>
          ))}
        </div>
      ) : (
        <div className="catalog-empty">
          <h2>{fa ? "دسته‌بندی‌ای برای نمایش نیست" : "No categories to display"}</h2>
          <p>{fa ? "دسته‌بندی‌های تازه پس از ایجاد در بخش مدیریت اینجا نمایش داده می‌شوند." : "New categories will appear here after they are created in the admin dashboard."}</p>
        </div>
      )}
    </section>
  );
}
