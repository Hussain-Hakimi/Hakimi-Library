"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { api, currentUser, ApiError, type User } from "@/lib/auth";
import { useLocale } from "@/i18n/locale-context";

type Stats = { books: number; published: number; pending_rights: number; users: number };
type Book = { title: string; slug: string; language: string };
type AdminUser = { id: number; username: string; email: string; role: string; is_suspended: boolean; can_publish_articles: boolean };

export default function AdminPage() {
  const locale = useLocale();
  const en = locale === "en";
  const router = useRouter();
  const [user, setUser] = useState<User | null>(null);
  const [stats, setStats] = useState<Stats | null>(null);
  const [books, setBooks] = useState<Book[]>([]);
  const [users, setUsers] = useState<AdminUser[]>([]);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    async function loadDashboard() {
      setError("");
      let profileLoaded = false;
      try {
        const current = await currentUser();
        profileLoaded = true;
        if (!["super_admin", "admin", "editor"].includes(current.role)) {
          setError(en ? "This account does not have dashboard access. Sign in with an administrator or editor account." : "این حساب به داشبورد دسترسی ندارد. با حساب مدیر یا ویراستار وارد شوید.");
          return;
        }
        if (!active) return;
        setUser(current);
        const [summary, bookList, userList] = await Promise.all([
          api<Stats>("/admin/dashboard/"),
          api<Book[]>("/admin/books/"),
          current.role === "super_admin" || current.role === "admin"
            ? api<AdminUser[]>("/admin/users/")
            : Promise.resolve([]),
        ]);
        if (!active) return;
        setStats(summary);
        setBooks(bookList);
        setUsers(userList);
      } catch (reason) {
        if (!active) return;
        if (reason instanceof ApiError && (reason.status === 401 || reason.status === 403) && !profileLoaded) {
          router.replace("/login");
          return;
        }
        setError(reason instanceof Error ? reason.message : (en ? "The dashboard could not load." : "بارگذاری داشبورد انجام نشد."));
      }
    }
    void loadDashboard();
    return () => { active = false; };
  }, [router, en]);

  async function updateUser(id: number, changes: Partial<AdminUser>) {
    try {
      await api("/admin/users/", { method: "PATCH", body: JSON.stringify({ id, ...changes }) });
      setUsers((current) => current.map((item) => item.id === id ? { ...item, ...changes } : item));
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : (en ? "The user could not be updated." : "تغییر کاربر انجام نشد."));
    }
  }

  if (!user || !stats) {
    return (
      <section className="admin-page container" aria-live="polite">
        <p className="eyebrow">{en ? "Administration" : "مدیریت"}</p>
        <h1>{en ? "BargDanesh control center" : "مرکز مدیریت برگ دانش"}</h1>
        {error ? (
          <div className="account-panel" role="alert">
            <div><strong>{en ? "Dashboard could not load" : "داشبورد بارگذاری نشد"}</strong><p>{error}</p></div>
            <div className="admin-main-actions">
              <button className="button primary" type="button" onClick={() => window.location.reload()}>{en ? "Try again" : "تلاش دوباره"}</button>
              <Link className="button secondary" href="/account">{en ? "Account" : "حساب کاربری"}</Link>
            </div>
          </div>
        ) : (
          <p aria-live="polite">{en ? "Checking administrator access and loading dashboard…" : "در حال بررسی دسترسی مدیر و بارگذاری داشبورد…"}</p>
        )}
      </section>
    );
  }

  const roleLabel: Record<string, string> = {
    super_admin: en ? "Super administrator" : "مدیر ارشد",
    admin: en ? "Administrator" : "مدیر",
    editor: en ? "Editor" : "ویراستار",
  };

  return (
    <section className="admin-page container">
      <p className="eyebrow">{en ? "Administration" : "مدیریت"}</p>
      <h1>{en ? "BargDanesh control center" : "مرکز مدیریت برگ دانش"}</h1>
      <p className="admin-intro">{en ? "Signed in as" : "واردشده با نقش"}: {roleLabel[user.role] ?? user.role}</p>
      <div className="admin-main-actions">
        <Link className="button primary" href="/admin/uploads">{en ? "Book uploads & rights review" : "بارگذاری کتاب و بررسی حقوق"}</Link>
        <Link className="button secondary" href="/admin/books">{en ? "Manage books" : "مدیریت کتاب‌ها"}</Link>
        <Link className="button secondary" href="/admin/articles">{en ? "Manage articles" : "مدیریت مقاله‌ها"}</Link>
        {(user.role === "super_admin" || user.role === "admin") && <Link className="button secondary" href="/admin/categories">{en ? "Manage categories" : "مدیریت دسته‌بندی‌ها"}</Link>}
      </div>
      {error && <p className="form-error" role="alert">{error}</p>}
      <div className="account-panel">
        <div><span>{en ? "Total books" : "کل کتاب‌ها"}</span><strong>{stats.books}</strong></div>
        <div><span>{en ? "Published" : "منتشرشده"}</span><strong>{stats.published}</strong></div>
        <div><span>{en ? "Rights pending" : "در انتظار بررسی حقوق"}</span><strong>{stats.pending_rights}</strong></div>
        <div><span>{en ? "Users" : "کاربران"}</span><strong>{stats.users}</strong></div>
      </div>
      <section className="admin-table">
        <h2>{en ? "Books" : "کتاب‌ها"}</h2>
        <table>
          <thead><tr><th>{en ? "Title" : "عنوان"}</th><th>{en ? "Language" : "زبان"}</th><th>{en ? "Slug" : "شناسه"}</th></tr></thead>
          <tbody>{books.map((book) => <tr key={book.slug}><td>{book.title}</td><td>{book.language}</td><td>{book.slug}</td></tr>)}</tbody>
        </table>
      </section>
      {users.length > 0 && (
        <section className="admin-table">
          <h2>{en ? "User management" : "مدیریت کاربران"}</h2>
          <table>
            <thead><tr><th>{en ? "User" : "کاربر"}</th><th>{en ? "Role" : "نقش"}</th><th>{en ? "Article publishing" : "انتشار مقاله"}</th><th>{en ? "Account status" : "وضعیت حساب"}</th></tr></thead>
            <tbody>{users.map((item) => <tr key={item.id}>
              <td>{item.username}<small>{item.email}</small></td>
              <td>{user.role === "super_admin" && item.role !== "super_admin" ? (
                <select aria-label={en ? `Role for ${item.username}` : `نقش ${item.username}`} value={item.role} onChange={(event) => updateUser(item.id, { role: event.target.value })}>
                  <option value="member">{en ? "Member" : "عضو"}</option>
                  <option value="editor">{en ? "Editor" : "ویراستار"}</option>
                  <option value="moderator">{en ? "Moderator" : "ناظر"}</option>
                  <option value="admin">{en ? "Administrator" : "مدیر"}</option>
                </select>
              ) : roleLabel[item.role] ?? item.role}</td>
              <td>{item.role === "editor" ? <label className="permission-toggle"><input type="checkbox" checked={item.can_publish_articles} onChange={(event) => updateUser(item.id, { can_publish_articles: event.target.checked })} /><span>{en ? "Can publish" : "اجازهٔ انتشار"}</span></label> : "—"}</td>
              <td><button type="button" onClick={() => updateUser(item.id, { is_suspended: !item.is_suspended })}>{item.is_suspended ? (en ? "Reactivate" : "فعال‌سازی") : (en ? "Suspend" : "تعلیق")}</button></td>
            </tr>)}</tbody>
          </table>
        </section>
      )}
    </section>
  );
}
