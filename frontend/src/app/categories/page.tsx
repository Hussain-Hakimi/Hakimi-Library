import Link from "next/link";
import { categoryLabel } from "@/i18n/category-label";
import { cookies } from "next/headers";
import { getCategories } from "@/lib/catalog";

export default async function CategoriesPage() {
  const categories = await getCategories();
  const en = (await cookies()).get("hakimi-library-locale")?.value === "en";
  const label = (category: { name: string; name_en?: string; name_fa?: string }) => categoryLabel(category, en ? "en" : "fa");
  const description = (category: { description: string; description_en?: string; description_fa?: string }) => (en ? category.description_en : category.description_fa) || category.description;
  return (
    <section className="categories-page container">
      <p className="eyebrow">{en ? "Explore by subject" : "مرور موضوعی"}</p>
      <h1>{en ? "Categories" : "دسته‌بندی‌ها"}</h1>
      {categories?.length ? <div className="category-grid">{categories.map(category => <Link key={category.slug} href={`/books?category=${category.slug}`}><span>{category.book_count ?? 0} {en ? "books" : "کتاب"}</span><h2>{label(category)}</h2><p>{description(category)}</p></Link>)}</div> : <div className="catalog-empty"><h2>{en ? "No categories to display" : "دسته‌بندی‌ای برای نمایش نیست"}</h2><p>{en ? "Categories will appear here when they are added by an administrator." : "دسته‌بندی‌ها پس از ایجاد توسط مدیر در اینجا نمایش داده می‌شوند."}</p></div>}
    </section>
  );
}
