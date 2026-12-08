"use client";
import { ChangeEvent, FormEvent, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { api, currentUser } from "@/lib/auth";
import { useLocale } from "@/i18n/locale-context";

type ImportItem = { id: number; row_number: number; filename: string; status: string; error_message: string; book: number | null };
type Import = { id: number; summary: Record<string, number>; items: ImportItem[] };
type RightsBook = { id: number; title: string; authors: string[]; rights_status: string; rights_evidence_url: string; has_verified_file: boolean };

export default function UploadManagementPage() {
  const en = useLocale() === "en";
  const router = useRouter();
  const [batch, setBatch] = useState<Import | null>(null);
  const [rights, setRights] = useState<RightsBook[]>([]);
  const [message, setMessage] = useState("");
  useEffect(() => {
    currentUser().then(user => {
      if (!["super_admin", "admin", "editor", "moderator"].includes(user.role)) throw new Error("Not authorized");
      return api<RightsBook[]>("/admin/rights-review/");
    }).then(setRights).catch(() => router.replace("/account"));
  }, [router]);

  async function importCsv(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0]; if (!file) return;
    try {
      const result = await api<Import>("/admin/imports/csv/", { method: "POST", body: JSON.stringify({ filename: file.name, csv: await file.text() }) });
      setBatch(result);
      setMessage(en ? "CSV validated. Convert ready rows into book records." : "فایل CSV بررسی شد. ردیف‌های آماده را به کتاب تبدیل کنید.");
    } catch (error) { setMessage(error instanceof Error ? error.message : (en ? "CSV import failed." : "ورود CSV انجام نشد.")); }
  }
  async function createBook(item: ImportItem) {
    try {
      const result = await api<{ book_id: number }>(`/admin/imports/items/${item.id}/book/`, { method: "POST" });
      setBatch(current => current && ({ ...current, items: current.items.map(row => row.id === item.id ? { ...row, book: result.book_id, status: "pending" } : row) }));
    } catch (error) { setMessage(error instanceof Error ? error.message : (en ? "Could not create book." : "ساخت کتاب انجام نشد.")); }
  }
  async function uploadPdf(event: ChangeEvent<HTMLInputElement>, item: ImportItem) {
    const file = event.target.files?.[0]; if (!file || !item.book) return;
    try {
      const ticket = await api<{ file: { id: number }; upload_url: string }>("/admin/uploads/authorize/", { method: "POST", body: JSON.stringify({ book_id: item.book, filename: file.name, size_bytes: file.size }) });
      const response = await fetch(ticket.upload_url, { method: "PUT", headers: { "Content-Type": "application/pdf" }, body: file });
      if (!response.ok) throw new Error(en ? "Direct upload to private storage failed." : "بارگذاری مستقیم در فضای خصوصی ناموفق بود.");
      await api(`/admin/uploads/${ticket.file.id}/verify/`, { method: "POST" });
      setMessage(en ? `${file.name} was verified successfully.` : `${file.name} با موفقیت اعتبارسنجی شد.`);
    } catch (error) { setMessage(error instanceof Error ? error.message : (en ? "Upload failed." : "بارگذاری انجام نشد.")); }
  }
  async function approve(event: FormEvent<HTMLFormElement>, book: RightsBook) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    try {
      await api("/admin/rights-review/", { method: "PATCH", body: JSON.stringify({ book_id: book.id, rights_review_status: form.get("rights_review_status"), rights_status: form.get("rights_status"), rights_evidence_url: form.get("rights_evidence_url") }) });
      setRights(current => current.filter(item => item.id !== book.id));
      setMessage(en ? "Rights decision saved." : "تصمیم حقوقی ثبت شد.");
    } catch (error) { setMessage(error instanceof Error ? error.message : (en ? "Could not save the decision." : "تصمیم ثبت نشد.")); }
  }

  return <section className="admin-page container">
    <p className="eyebrow">{en ? "Bulk import and rights" : "ورود گروهی و حقوق"}</p>
    <h1>{en ? "Secure book uploads" : "بارگذاری امن کتاب‌ها"}</h1>
    <p className="admin-intro">{en ? "PDF files are uploaded directly from your browser to private object storage using a short-lived upload permission. They do not pass through the application server." : "PDFها از مرورگر با مجوز کوتاه‌مدت مستقیماً به فضای ذخیره‌سازی خصوصی فرستاده می‌شوند و از سرور برنامه عبور نمی‌کنند."}</p>
    <div className="admin-main-actions"><Link className="button secondary" href="/admin">{en ? "Back to dashboard" : "بازگشت به داشبورد"}</Link></div>
    {message && <p className="form-message" role="status">{message}</p>}
    <section className="upload-panel"><h2>{en ? "1. Import metadata" : "۱. ورود اطلاعات کتاب"}</h2><p>{en ? "Required CSV columns:" : "ستون‌های لازم:"} <code>filename,title,author,language</code>.</p><input type="file" accept=".csv,text/csv" onChange={importCsv} />
      {batch && <><p>{en ? "Summary" : "خلاصه"}: {Object.entries(batch.summary).map(([status, count]) => `${status}: ${count}`).join(" · ")}</p><div className="admin-table"><table><thead><tr><th>{en ? "Row" : "ردیف"}</th><th>PDF</th><th>{en ? "Status" : "وضعیت"}</th><th>{en ? "Action" : "عمل"}</th></tr></thead><tbody>{batch.items.map(item => <tr key={item.id}><td>{item.row_number}</td><td>{item.filename}</td><td>{item.error_message || item.status}</td><td>{item.status === "ready" ? <button type="button" onClick={() => createBook(item)}>{en ? "Create book" : "ساخت کتاب"}</button> : item.book ? <label className="file-button">{en ? "Choose PDF" : "انتخاب PDF"}<input type="file" accept="application/pdf,.pdf" onChange={event => uploadPdf(event, item)} /></label> : "—"}</td></tr>)}</tbody></table></div></>}
    </section>
    <section className="upload-panel"><h2>{en ? "2. Copyright review" : "۲. بررسی حقوق نشر"}</h2>
      {rights.length ? rights.map(book => <form key={book.id} className="rights-card" onSubmit={event => approve(event, book)}>
        <div><strong>{book.title}</strong><p>{book.authors.join(en ? ", " : "، ")}</p><p>{book.has_verified_file ? (en ? "Private file verified" : "فایل خصوصی تأیید شده") : (en ? "No verified file" : "فایل تأییدشده ندارد")}</p></div>
        <select name="rights_status" defaultValue={book.rights_status}><option value="unknown">{en ? "Unknown" : "نامشخص"}</option><option value="public_domain">{en ? "Public domain" : "مالکیت عمومی"}</option><option value="open_access">{en ? "Open access" : "دسترسی باز"}</option><option value="creative_commons">Creative Commons</option><option value="permission_granted">{en ? "Explicit permission" : "اجازهٔ صریح"}</option><option value="restricted">{en ? "Restricted" : "محدود"}</option></select>
        <input name="rights_evidence_url" type="url" placeholder={en ? "Rights evidence URL" : "نشانی مدرک حقوق"} defaultValue={book.rights_evidence_url} />
        <select name="rights_review_status" defaultValue="approved"><option value="approved">{en ? "Approve" : "تأیید"}</option><option value="rejected">{en ? "Reject" : "رد"}</option></select>
        <button>{en ? "Save decision" : "ثبت تصمیم"}</button>
      </form>) : <p>{en ? "No books are waiting for rights review." : "موردی برای بررسی حقوق وجود ندارد."}</p>}
    </section>
  </section>;
}
