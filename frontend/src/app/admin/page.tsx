"use client";

import { useCallback, useEffect, useState } from "react";
import type { FormEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { api, currentUser } from "@/lib/auth";
import { useLocale } from "@/i18n/locale-context";

type Stats = { books: number; published: number; pending_rights: number; users: number };
type Book = { title: string; slug: string; language: string };
type User = { id: number; username: string; email: string; role: string; is_suspended: boolean; can_publish_articles: boolean };
type Category = { name: string; name_fa: string; name_en: string; slug: string; description: string; book_count: number };

export default function AdminPage() {
  const router = useRouter();
  const locale = useLocale();
  const fa = locale === "fa";
  const [stats, setStats] = useState<Stats | null>(null);
  const [books, setBooks] = useState<Book[]>([]);
  const [users, setUsers] = useState<User[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [editing, setEditing] = useState<Category | null>(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const loadCategories = useCallback(async () => {
    const result = await api<Category[]>("/admin/categories/");
    setCategories(result);
  }, []);

  useEffect(() => {
    currentUser()
      .then((user) => {
        if (!["super_admin", "admin", "editor", "moderator"].includes(user.role)) {
          throw new Error("Not permitted");
        }
        return Promise.all([
          api<Stats>("/admin/dashboard/"),
          api<Book[]>("/admin/books/"),
          api<Category[]>("/admin/categories/"),
          user.role === "super_admin" || user.role === "admin"
            ? api<User[]>("/admin/users/")
            : Promise.resolve([]),
        ]);
      })
      .then(([dashboard, bookList, categoryList, userList]) => {
        setStats(dashboard);
        setBooks(bookList);
        setCategories(categoryList);
        setUsers(userList);
      })
      .catch(() => router.replace("/account"));
  }, [router]);

  const copy = fa
    ? {
        checking: "در حال بررسی دسترسی مدیر…",
        eyebrow: "مدیریت کتابخانه",
        title: "مرکز مدیریت برگ دانش",
        uploads: "بارگذاری PDF و بررسی حقوق",
        articles: "مدیریت مقالات",
        totalBooks: "کل کتاب‌ها",
        published: "منتشرشده",
        pending: "در انتظار بررسی حقوق",
        users: "کاربران",
        books: "کتاب‌ها",
        bookTitle: "عنوان",
        language: "زبان",
        slug: "نشانی",
        categories: "دسته‌بندی کتاب‌ها",
        newCategory: "دسته‌بندی تازه",
        editCategory: "ویرایش دسته‌بندی",
        canonicalName: "نام اصلی (برای نشانی)",
        persianName: "نام فارسی",
        englishName: "نام انگلیسی",
        description: "توضیح",
        save: "ذخیره",
        create: "ایجاد دسته‌بندی",
        cancel: "لغو ویرایش",
        categoryName: "نام",
        booksCount: "تعداد کتاب",
        actions: "عملیات",
        edit: "ویرایش",
        delete: "حذف",
        deleteConfirm: "این دسته‌بندی حذف شود؟",
        usedCategory: "ابتدا این دسته‌بندی را از کتاب‌های مرتبط بردارید.",
        categorySaved: "دسته‌بندی ذخیره شد.",
        categoryDeleted: "دسته‌بندی حذف شد.",
        categoryFailed: "ذخیره دسته‌بندی انجام نشد.",
        operationFailed: "عملیات انجام نشد.",
        usersHeading: "مدیریت کاربران",
        role: "نقش",
        publishPermission: "اجازهٔ انتشار مقاله",
        status: "وضعیت",
        enable: "فعال‌سازی",
        suspend: "تعلیق",
        active: "فعال",
        suspended: "تعلیق‌شده",
        noCategories: "هنوز دسته‌بندی‌ای ایجاد نشده است.",
      }
    : {
        checking: "Checking administrator access…",
        eyebrow: "LIBRARY MANAGEMENT",
        title: "BargDanesh Admin Center",
        uploads: "PDF uploads & rights review",
        articles: "Manage articles",
        totalBooks: "Total books",
        published: "Published",
        pending: "Pending rights review",
        users: "Users",
        books: "Books",
        bookTitle: "Title",
        language: "Language",
        slug: "Slug",
        categories: "Book categories",
        newCategory: "New category",
        editCategory: "Edit category",
        canonicalName: "Canonical name (for URL)",
        persianName: "Persian name",
        englishName: "English name",
        description: "Description",
        save: "Save",
        create: "Create category",
        cancel: "Cancel editing",
        categoryName: "Name",
        booksCount: "Books",
        actions: "Actions",
        edit: "Edit",
        delete: "Delete",
        deleteConfirm: "Delete this category?",
        usedCategory: "Remove this category from its books before deleting it.",
        categorySaved: "Category saved.",
        categoryDeleted: "Category deleted.",
        categoryFailed: "Could not save the category.",
        operationFailed: "The operation could not be completed.",
        usersHeading: "User management",
        role: "Role",
        publishPermission: "Article publishing",
        status: "Status",
        enable: "Activate",
        suspend: "Suspend",
        active: "Active",
        suspended: "Suspended",
        noCategories: "No categories have been created yet.",
      };

  async function saveCategory(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const formElement = event.currentTarget;
    const form = new FormData(formElement);
    const payload = {
      name: String(form.get("name") || "").trim(),
      name_fa: String(form.get("name_fa") || "").trim(),
      name_en: String(form.get("name_en") || "").trim(),
      description: String(form.get("description") || "").trim(),
    };
    try {
      if (editing) {
        await api("/admin/categories/", {
          method: "PATCH",
          body: JSON.stringify({ slug: editing.slug, ...payload }),
        });
      } else {
        await api("/admin/categories/", { method: "POST", body: JSON.stringify(payload) });
      }
      setEditing(null);
      formElement.reset();
      await loadCategories();
      setNotice(copy.categorySaved);
      setError("");
    } catch (err) {
      setError(err instanceof Error ? err.message : copy.categoryFailed);
    }
  }

  async function deleteCategory(category: Category) {
    if (!window.confirm(copy.deleteConfirm)) return;
    try {
      await api("/admin/categories/?slug=" + encodeURIComponent(category.slug), { method: "DELETE" });
      await loadCategories();
      setNotice(copy.categoryDeleted);
      setError("");
    } catch (err) {
      setError(err instanceof Error ? err.message : copy.usedCategory);
    }
  }

  async function suspend(user: User) {
    if (!window.confirm(`${user.username} — ${copy.suspend}?`)) return;
    try {
      await api("/admin/users/", {
        method: "PATCH",
        body: JSON.stringify({ id: user.id, is_suspended: !user.is_suspended }),
      });
      setUsers((current) => current.map((item) =>
        item.id === user.id ? { ...item, is_suspended: !item.is_suspended } : item,
      ));
    } catch {
      setError(copy.operationFailed);
    }
  }

  async function grantPublishing(user: User, allowed: boolean) {
    try {
      await api("/admin/users/", {
        method: "PATCH",
        body: JSON.stringify({ id: user.id, can_publish_articles: allowed }),
      });
      setUsers((current) => current.map((item) =>
        item.id === user.id ? { ...item, can_publish_articles: allowed } : item,
      ));
    } catch (err) {
      setError(err instanceof Error ? err.message : copy.operationFailed);
    }
  }

  if (!stats) {
    return <section className="library-page container">{copy.checking}</section>;
  }

  return (
    <section className="admin-page container" dir={fa ? "rtl" : "ltr"}>
      <p className="eyebrow">{copy.eyebrow}</p>
      <h1>{copy.title}</h1>
      <div className="admin-main-actions">
        <Link className="button primary" href="/admin/uploads">{copy.uploads}</Link>
        <Link className="button secondary" href="/admin/articles">{copy.articles}</Link>
      </div>
      {error && <p className="form-error" role="alert">{error}</p>}
      {notice && <p className="form-success" role="status">{notice}</p>}

      <div className="account-panel">
        <div><span>{copy.totalBooks}</span><strong>{stats.books}</strong></div>
        <div><span>{copy.published}</span><strong>{stats.published}</strong></div>
        <div><span>{copy.pending}</span><strong>{stats.pending_rights}</strong></div>
        <div><span>{copy.users}</span><strong>{stats.users}</strong></div>
      </div>

      <section className="admin-table">
        <h2>{copy.books}</h2>
        <table>
          <thead><tr><th>{copy.bookTitle}</th><th>{copy.language}</th><th>{copy.slug}</th></tr></thead>
          <tbody>{books.map((book) => (
            <tr key={book.slug}><td>{book.title}</td><td>{book.language}</td><td>{book.slug}</td></tr>
          ))}</tbody>
        </table>
      </section>

      <section className="admin-table">
        <h2>{editing ? copy.editCategory : copy.newCategory}</h2>
        <form key={editing?.slug ?? "new-category"} onSubmit={saveCategory}>
          <input name="name" required placeholder={copy.canonicalName} defaultValue={editing?.name ?? ""} />
          <input name="name_fa" placeholder={copy.persianName} defaultValue={editing?.name_fa ?? ""} />
          <input name="name_en" placeholder={copy.englishName} defaultValue={editing?.name_en ?? ""} />
          <input name="description" placeholder={copy.description} defaultValue={editing?.description ?? ""} />
          <button type="submit">{editing ? copy.save : copy.create}</button>
          {editing && <button type="button" className="button secondary" onClick={() => setEditing(null)}>{copy.cancel}</button>}
        </form>
        {categories.length ? (
          <table>
            <thead><tr><th>{copy.categoryName}</th><th>{copy.booksCount}</th><th>{copy.actions}</th></tr></thead>
            <tbody>{categories.map((category) => (
              <tr key={category.slug}>
                <td>
                  <strong>{category.name_fa || category.name}</strong>
                  <small>{category.name_en || category.name}</small>
                  <small>{category.slug}</small>
                </td>
                <td>{category.book_count}</td>
                <td>
                  <button type="button" onClick={() => setEditing(category)}>{copy.edit}</button>
                  <button type="button" disabled={category.book_count > 0} onClick={() => deleteCategory(category)}>{copy.delete}</button>
                </td>
              </tr>
            ))}</tbody>
          </table>
        ) : <p>{copy.noCategories}</p>}
      </section>

      {users.length > 0 && (
        <section className="admin-table">
          <h2>{copy.usersHeading}</h2>
          <table>
            <thead><tr><th>{copy.users}</th><th>{copy.role}</th><th>{copy.publishPermission}</th><th>{copy.status}</th></tr></thead>
            <tbody>{users.map((user) => (
              <tr key={user.id}>
                <td>{user.username}<small>{user.email}</small></td>
                <td>{user.role}</td>
                <td>{user.role === "editor" ? (
                  <label className="permission-toggle">
                    <input type="checkbox" checked={user.can_publish_articles} onChange={(event) => grantPublishing(user, event.target.checked)} />
                    <span>{copy.publishPermission}</span>
                  </label>
                ) : "—"}</td>
                <td>
                  <button type="button" onClick={() => suspend(user)}>
                    {user.is_suspended ? copy.enable : copy.suspend}
                  </button>
                  <small>{user.is_suspended ? copy.suspended : copy.active}</small>
                </td>
              </tr>
            ))}</tbody>
          </table>
        </section>
      )}
    </section>
  );
}
