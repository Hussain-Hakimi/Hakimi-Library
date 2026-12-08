"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { api, currentUser } from "@/lib/auth";
import { useLocale } from "@/i18n/locale-context";
import { categoryLabel } from "@/i18n/category-label";
import type { Category } from "@/lib/catalog";
import type { ArticleCategory } from "@/lib/articles";

type Kind = "books" | "articles";
type EditableCategory = {
  id?: number;
  name: string;
  name_en: string;
  name_fa: string;
  slug: string;
  description: string;
  description_en: string;
  description_fa: string;
  book_count?: number;
  article_count?: number;
};

const emptyCategory = (): EditableCategory => ({
  name: "", name_en: "", name_fa: "", slug: "",
  description: "", description_en: "", description_fa: "",
});

export default function CategoryManagementPage() {
  const locale = useLocale();
  const en = locale === "en";
  const router = useRouter();
  const [kind, setKind] = useState<Kind>("books");
  const [bookCategories, setBookCategories] = useState<Category[]>([]);
  const [articleCategories, setArticleCategories] = useState<ArticleCategory[]>([]);
  const [draft, setDraft] = useState<EditableCategory>(emptyCategory());
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    const [books, articles] = await Promise.all([
      api<Category[]>("/admin/categories/"),
      api<ArticleCategory[]>("/admin/article-categories/"),
    ]);
    setBookCategories(books);
    setArticleCategories(articles);
  }, []);

  useEffect(() => {
    currentUser()
      .then((user) => {
        if (!["super_admin", "admin"].includes(user.role)) throw new Error("Not authorized");
        return load();
      })
      .catch(() => router.replace("/account"));
  }, [load, router]);

  const categories = kind === "books" ? bookCategories : articleCategories;
  function edit(category: Category | ArticleCategory) {
    setDraft({
      id: category.id,
      name: category.name,
      name_en: category.name_en ?? "",
      name_fa: category.name_fa ?? "",
      slug: category.slug,
      description: category.description,
      description_en: category.description_en ?? "",
      description_fa: category.description_fa ?? "",
    });
    setMessage("");
  }

  async function save(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setMessage("");
    const endpoint = kind === "books" ? "/admin/categories/" : "/admin/article-categories/";
    try {
      await api(endpoint, {
        method: draft.id ? "PATCH" : "POST",
        body: JSON.stringify(draft),
      });
      setDraft(emptyCategory());
      await load();
      setMessage(en ? "Category saved." : "دسته‌بندی ذخیره شد.");
    } catch (reason) {
      setMessage(reason instanceof Error ? reason.message : (en ? "Could not save category." : "ذخیرهٔ دسته‌بندی انجام نشد."));
    } finally {
      setBusy(false);
    }
  }

  async function remove(category: Category | ArticleCategory) {
    const ok = window.confirm(en
      ? `Delete “${category.name}”? This may remove its book links.`
      : `دسته‌بندی «${category.name}» حذف شود؟ ارتباط آن با کتاب‌ها نیز حذف می‌شود.`);
    if (!ok) return;
    setBusy(true);
    try {
      const endpoint = kind === "books" ? "/admin/categories/" : "/admin/article-categories/";
      await api(endpoint, { method: "DELETE", body: JSON.stringify({ id: category.id }) });
      if (draft.id === category.id) setDraft(emptyCategory());
      await load();
      setMessage(en ? "Category deleted." : "دسته‌بندی حذف شد.");
    } catch (reason) {
      setMessage(reason instanceof Error ? reason.message : (en ? "Could not delete category." : "حذف دسته‌بندی انجام نشد."));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="admin-page container">
      <p className="eyebrow">{en ? "Content settings" : "تنظیمات محتوا"}</p>
      <h1>{en ? "Category management" : "مدیریت دسته‌بندی‌ها"}</h1>
      <div className="admin-main-actions">
        <Link className="button secondary" href="/admin">{en ? "Back to dashboard" : "بازگشت به داشبورد"}</Link>
        <button className={kind === "books" ? "button primary" : "button secondary"} type="button" onClick={() => { setKind("books"); setDraft(emptyCategory()); }}>{en ? "Book categories" : "دسته‌های کتاب"}</button>
        <button className={kind === "articles" ? "button primary" : "button secondary"} type="button" onClick={() => { setKind("articles"); setDraft(emptyCategory()); }}>{en ? "Article categories" : "دسته‌های مقاله"}</button>
      </div>
      {message && <p className="form-message" role="status">{message}</p>}
      <div className="settings-grid">
        <section className="admin-table">
          <h2>{en ? "Existing categories" : "دسته‌بندی‌های موجود"}</h2>
          {categories.length ? categories.map((category) => (
            <div className="admin-category-row" key={category.id ?? category.slug}>
              <div><strong>{categoryLabel(category, en ? "en" : "fa")}</strong><small>{category.slug}</small></div>
              <div className="admin-category-actions">
                <button type="button" disabled={busy} onClick={() => edit(category)}>{en ? "Edit" : "ویرایش"}</button>
                <button type="button" disabled={busy} onClick={() => remove(category)}>{en ? "Delete" : "حذف"}</button>
              </div>
            </div>
          )) : <p>{en ? "No categories yet." : "هنوز دسته‌بندی‌ای ایجاد نشده است."}</p>}
        </section>
        <form className="admin-category-form" onSubmit={save}>
          <h2>{draft.id ? (en ? "Edit category" : "ویرایش دسته‌بندی") : (en ? "Create category" : "ایجاد دسته‌بندی")}</h2>
          <label>{en ? "Internal / default name" : "نام اصلی"}
            <input required maxLength={120} value={draft.name} onChange={(event) => setDraft({ ...draft, name: event.target.value })} />
          </label>
          <label>{en ? "English name" : "نام انگلیسی"}
            <input required maxLength={120} value={draft.name_en} onChange={(event) => setDraft({ ...draft, name_en: event.target.value })} />
          </label>
          <label>Persian name
            <input required maxLength={120} dir="rtl" value={draft.name_fa} onChange={(event) => setDraft({ ...draft, name_fa: event.target.value })} />
          </label>
          <label>{en ? "Slug (optional)" : "شناسه (اختیاری)"}
            <input maxLength={140} value={draft.slug} onChange={(event) => setDraft({ ...draft, slug: event.target.value })} placeholder={en ? "Generated if empty" : "در صورت خالی بودن خودکار ساخته می‌شود"} />
          </label>
          <label>{en ? "Default description" : "توضیح اصلی"}
            <textarea rows={2} value={draft.description} onChange={(event) => setDraft({ ...draft, description: event.target.value })} />
          </label>
          <label>{en ? "English description" : "توضیح انگلیسی"}
            <textarea rows={2} value={draft.description_en} onChange={(event) => setDraft({ ...draft, description_en: event.target.value })} />
          </label>
          <label>Persian description
            <textarea rows={2} dir="rtl" value={draft.description_fa} onChange={(event) => setDraft({ ...draft, description_fa: event.target.value })} />
          </label>
          <div className="admin-main-actions">
            <button className="button primary" type="submit" disabled={busy}>{busy ? (en ? "Saving…" : "در حال ذخیره…") : (en ? "Save category" : "ذخیره دسته‌بندی")}</button>
            {draft.id && <button className="button secondary" type="button" onClick={() => setDraft(emptyCategory())}>{en ? "Cancel" : "انصراف"}</button>}
          </div>
        </form>
      </div>
    </section>
  );
}
