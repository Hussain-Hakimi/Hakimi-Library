"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { api, currentUser } from "@/lib/auth";
import { useLocale } from "@/i18n/locale-context";
import type { Category } from "@/lib/catalog";

type AdminBook = {
  id: number; title: string; title_en: string; title_fa: string; slug: string;
  authors: { name: string; name_en?: string; name_fa?: string }[];
  categories: Category[]; is_published: boolean; is_readable: boolean; is_downloadable: boolean;
  rights_review_status: string; rights_status: string; distribution_permission: string;
  language: string; original_title: string; original_language: string;
  publication_year: number | null; edition: string; short_description: string; description: string;
  publisher?: string; isbn10?: string; isbn13?: string; page_count?: number | null;
  has_verified_file: boolean; reader_count: number; save_count: number; download_count: number;
};

export default function ManageBooksPage() {
  const en = useLocale() === "en";
  const router = useRouter();
  const [books, setBooks] = useState<AdminBook[]>([]);
  const [role, setRole] = useState("");
  const [categories, setCategories] = useState<Category[]>([]);
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("all");
  const [editing, setEditing] = useState<AdminBook | null>(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    const [items, cats] = await Promise.all([
      api<AdminBook[]>("/admin/books/?all=true"),
      api<Category[]>("/admin/categories/"),
    ]);
    setBooks(items);
    setCategories(cats);
  }, []);

  useEffect(() => {
    currentUser().then(user => {
      if (!["super_admin", "admin"].includes(user.role)) throw new Error("Not authorized");
      setRole(user.role);
      return load();
    }).catch(() => router.replace("/account"));
  }, [load, router]);

  const filtered = useMemo(() => books.filter(book => {
    const text = [book.title, book.title_en, book.title_fa, book.slug, ...book.authors.map(a => a.name)].join(" ").toLowerCase();
    const matchesSearch = text.includes(search.trim().toLowerCase());
    const matchesStatus = status === "all" ||
      (status === "published" && book.is_published) ||
      (status === "unpublished" && !book.is_published) ||
      (status === "pending" && book.rights_review_status === "pending") ||
      (status === "rejected" && book.rights_review_status === "rejected");
    return matchesSearch && matchesStatus;
  }), [books, search, status]);

  async function save(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!editing) return;
    const form = new FormData(event.currentTarget);
    const split = (key: string) => String(form.get(key) || "").split(/[,،\n]/).map(v => v.trim()).filter(Boolean);
    const payload = {
      title_en: String(form.get("title_en") || ""), title_fa: String(form.get("title_fa") || ""),
      authors_en: split("authors_en"), authors_fa: split("authors_fa"),
      language: String(form.get("language") || ""), original_language: String(form.get("original_language") || ""),
      original_title: String(form.get("original_title") || ""), publication_year: String(form.get("publication_year") || "") || null,
      edition: String(form.get("edition") || ""), short_description: String(form.get("short_description") || ""),
      description: String(form.get("description") || ""), publisher: String(form.get("publisher") || ""),
      isbn10: String(form.get("isbn10") || ""), isbn13: String(form.get("isbn13") || ""),
      page_count: String(form.get("page_count") || "") || null, category_ids: form.getAll("category_ids").map(Number),
    };
    setBusy(true); setError(""); setMessage("");
    try {
      await api(`/admin/books/${editing.id}/metadata/`, { method: "PATCH", body: JSON.stringify(payload) });
      await load();
      setEditing(null);
      setMessage(en ? "Book details saved. If the book had an approved review, it has been returned for rights review." : "اطلاعات کتاب ذخیره شد. اگر کتاب قبلاً تأیید شده بود، دوباره برای بررسی حقوق فرستاده شد.");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : (en ? "Could not save book details." : "ذخیره اطلاعات کتاب انجام نشد."));
    } finally { setBusy(false); }
  }

  async function changePublication(book: AdminBook, publish: boolean) {
    if (publish && (book.rights_review_status !== "approved" || !["granted", "not_required"].includes(book.distribution_permission) || !book.has_verified_file)) {
      setError(en ? "This book cannot be published: rights approval, distribution permission, and a verified PDF are required." : "این کتاب قابل انتشار نیست؛ تأیید حقوق، اجازه توزیع و PDF تأییدشده لازم است.");
      return;
    }
    if (!window.confirm(en ? (publish ? "Publish this book?" : "Unpublish this book?") : (publish ? "این کتاب منتشر شود؟" : "انتشار این کتاب لغو شود؟"))) return;
    setBusy(true); setError(""); setMessage("");
    try {
      await api("/admin/books/", { method: "PATCH", body: JSON.stringify({ id: book.id, is_published: publish }) });
      await load();
      setMessage(en ? "Publication status updated." : "وضعیت انتشار به‌روزرسانی شد.");
    } catch (reason) { setError(reason instanceof Error ? reason.message : "Could not update publication status."); }
    finally { setBusy(false); }
  }

  return <section className="admin-page container">
    <p className="eyebrow">{en ? "Library administration" : "مدیریت کتابخانه"}</p>
    <h1>{en ? "Manage books" : "مدیریت کتاب‌ها"}</h1>
    <div className="admin-main-actions">
      <Link className="button secondary" href="/admin">{en ? "Dashboard" : "داشبورد"}</Link>
      <Link className="button primary" href="/admin/uploads">{en ? "Upload / rights review" : "بارگذاری و بررسی حقوق"}</Link>
    </div>
    {message && <p className="form-message" role="status">{message}</p>}
    {error && <p className="form-error" role="alert">{error}</p>}
    <div className="admin-main-actions">
      <input aria-label={en ? "Search books" : "جستجوی کتاب"} placeholder={en ? "Search title, author or slug…" : "جستجوی عنوان، نویسنده یا شناسه…"} value={search} onChange={e => setSearch(e.target.value)} />
      <select aria-label={en ? "Filter books" : "فیلتر کتاب‌ها"} value={status} onChange={e => setStatus(e.target.value)}>
        <option value="all">{en ? "All books" : "همه کتاب‌ها"}</option><option value="published">{en ? "Published" : "منتشرشده"}</option>
        <option value="unpublished">{en ? "Unpublished" : "منتشرنشده"}</option><option value="pending">{en ? "Rights pending" : "در انتظار بررسی حقوق"}</option><option value="rejected">{en ? "Rejected" : "ردشده"}</option>
      </select>
      <span>{filtered.length} / {books.length}</span>
    </div>
    <p className="admin-intro">{en ? "Readers = distinct accounts with a reading history; saves = current bookmarks; downloads = successfully issued private PDF download links (not a claim that the file transfer completed)." : "خوانندگان = حساب‌های دارای سابقه مطالعه؛ ذخیره‌ها = نشانک‌های فعلی؛ دانلودها = لینک‌های خصوصی PDF که با موفقیت صادر شده‌اند (نه تأیید تکمیل انتقال فایل)."}</p>
    <div className="admin-table">
      <table><thead><tr><th>{en ? "Book" : "کتاب"}</th><th>{en ? "Categories" : "دسته‌بندی‌ها"}</th><th>{en ? "Readers" : "خوانندگان"}</th><th>{en ? "Saves" : "ذخیره‌ها"}</th><th>{en ? "Download links" : "لینک‌های دانلود"}</th><th>{en ? "Rights review" : "بررسی حقوق"}</th><th>{en ? "Publication" : "انتشار"}</th><th>{en ? "Actions" : "عملیات"}</th></tr></thead>
        <tbody>{filtered.map(book => <tr key={book.id}>
          <td><strong>{en ? (book.title_en || book.title) : (book.title_fa || book.title)}</strong><small>{book.authors.map(a => en ? (a.name_en || a.name) : (a.name_fa || a.name)).join(", ")}</small><small>{book.slug}</small></td>
          <td>{book.categories.map(c => en ? (c.name_en || c.name) : (c.name_fa || c.name)).join(", ") || "—"}</td>
          <td>{book.reader_count}</td><td>{book.save_count}</td><td>{book.download_count}</td><td>{book.rights_review_status}</td><td>{book.is_published ? (en ? "Published" : "منتشرشده") : (en ? "Unpublished" : "منتشرنشده")}</td>
          <td><div className="admin-category-actions">
            <button type="button" disabled={busy || (book.is_published && role !== "super_admin")} onClick={() => setEditing(book)}>{en ? "Edit details" : "ویرایش اطلاعات"}</button>
            <button type="button" disabled={busy} onClick={() => void changePublication(book, !book.is_published)}>{book.is_published ? (en ? "Unpublish" : "لغو انتشار") : (en ? "Publish" : "انتشار")}</button>
          </div></td>
        </tr>)}</tbody>
      </table>
      {!filtered.length && <p>{en ? "No matching books." : "کتابی مطابق جستجو پیدا نشد."}</p>}
    </div>
    {editing && <form className="admin-category-form" onSubmit={save}>
      <h2>{en ? "Edit book metadata" : "ویرایش اطلاعات کتاب"}</h2>
      <p>{en ? "The PDF is not re-uploaded. Editing a published or approved book is restricted to Super Admin and automatically unpublishes it for a fresh rights review." : "فایل PDF دوباره بارگذاری نمی‌شود. ویرایش کتاب منتشرشده یا تأییدشده فقط برای مدیر ارشد است و کتاب را برای بررسی دوباره از انتشار خارج می‌کند."}</p>
      <label>{en ? "English title" : "عنوان انگلیسی"}<input name="title_en" defaultValue={editing.title_en} /></label>
      <label>{en ? "Persian title" : "عنوان فارسی"}<input name="title_fa" dir="rtl" defaultValue={editing.title_fa} /></label>
      <label>{en ? "Authors (English, comma-separated)" : "نویسندگان (انگلیسی، با ویرگول جدا شوند)"}<input name="authors_en" defaultValue={editing.authors.map(a => a.name_en || a.name).join(", ")} /></label>
      <label>{en ? "Authors (Persian, comma-separated)" : "نویسندگان (فارسی، با ویرگول جدا شوند)"}<input name="authors_fa" dir="rtl" defaultValue={editing.authors.map(a => a.name_fa || "").filter(Boolean).join(", ")} /></label>
      <label>{en ? "Book language" : "زبان کتاب"}<select name="language" defaultValue={editing.language}>{["fa","en","ar","multi","other"].map(v => <option key={v} value={v}>{v}</option>)}</select></label>
      <label>{en ? "Original language" : "زبان اصلی"}<select name="original_language" defaultValue={editing.original_language}><option value="">{en ? "Not specified" : "مشخص نیست"}</option>{["fa","en","ar","multi","other"].map(v => <option key={v} value={v}>{v}</option>)}</select></label>
      <label>{en ? "Original title" : "عنوان اصلی"}<input name="original_title" defaultValue={editing.original_title} /></label>
      <label>{en ? "Publication year" : "سال انتشار"}<input name="publication_year" type="number" min="1000" max="2100" defaultValue={editing.publication_year ?? ""} /></label>
      <label>{en ? "Edition" : "نسخه"}<input name="edition" defaultValue={editing.edition} /></label>
      <label>{en ? "Publisher" : "ناشر"}<input name="publisher" defaultValue={editing.publisher || ""} /></label>
      <label>ISBN-10<input name="isbn10" defaultValue={editing.isbn10 || ""} /></label>
      <label>ISBN-13<input name="isbn13" defaultValue={editing.isbn13 || ""} /></label>
      <label>{en ? "Page count" : "تعداد صفحات"}<input name="page_count" type="number" min="1" defaultValue={editing.page_count ?? ""} /></label>
      <label>{en ? "Short description" : "توضیح کوتاه"}<textarea name="short_description" defaultValue={editing.short_description} /></label>
      <label>{en ? "Full description" : "توضیحات کامل"}<textarea name="description" defaultValue={editing.description} /></label>
      <fieldset><legend>{en ? "Categories (multiple allowed)" : "دسته‌بندی‌ها (انتخاب چندگانه)"}</legend>{categories.map(c => <label key={c.id}><input type="checkbox" name="category_ids" value={c.id} defaultChecked={editing.categories.some(item => item.id === c.id)} />{en ? (c.name_en || c.name) : (c.name_fa || c.name)}</label>)}</fieldset>
      <div className="admin-main-actions"><button className="button primary" disabled={busy} type="submit">{busy ? (en ? "Saving…" : "در حال ذخیره…") : (en ? "Save changes" : "ذخیره تغییرات")}</button><button className="button secondary" type="button" onClick={() => setEditing(null)}>{en ? "Cancel" : "انصراف"}</button></div>
    </form>}
  </section>;
}
