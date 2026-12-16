"use client";
import { ChangeEvent, FormEvent, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { api, currentUser } from "@/lib/auth";
import { suggestBookTitleFromPdfFilename } from "@/lib/book-upload";
import { useLocale } from "@/i18n/locale-context";

type ImportItem = { id: number; row_number: number; filename: string; status: string; error_message: string; book: number | null };
type Import = { id: number; summary: Record<string, number>; items: ImportItem[] };
type BookAssetUpload = { public_id: string; kind: "cover" | "rights_evidence"; filename: string; content_type: string; size_bytes: number; sha256: string; status: string; url: string };
type UploadSession = { id: number; filename: string; size_bytes: number; status: string; metadata: Record<string, unknown>; failure_reason: string; expires_at: string; book_id: number | null; sha256: string; assets?: BookAssetUpload[] };
type Category = { id: number; name: string; name_en: string; name_fa: string };
type Duplicate = { id: number; title: string };
type RightsBook = { id: number; title: string; title_en: string; title_fa: string; authors: { name: string; name_en: string; name_fa: string }[]; rights_status: string; distribution_permission: string; permission_source: string; rights_evidence_url: string; rights_review_notes: string; license_name: string; evidence_files: { public_id: string; filename: string; content_type: string; size_bytes: number; sha256: string; download_url: string }[]; has_verified_file: boolean };
type AdminBook = { id: number; title: string; title_en: string; title_fa: string; slug: string; authors: { name: string; name_en?: string; name_fa?: string }[]; categories: Category[]; language: string; original_title: string; original_language: string; description: string; short_description: string; publisher: string; publication_year: number | null; edition: string; isbn10: string; isbn13: string; page_count: number | null; keywords: string[]; cover_image_url: string; source_of_pdf: string; rights_holder: string; distribution_permission: string; permission_source: string; rights_evidence_url: string; license_name: string; rights_review_notes: string; is_published: boolean; is_readable: boolean; is_downloadable: boolean; rights_review_status: string; rights_status: string; has_verified_file: boolean };

export default function UploadManagementPage() {
  const en = useLocale() === "en";
  const router = useRouter();
  const [batch, setBatch] = useState<Import | null>(null);
  const [rights, setRights] = useState<RightsBook[]>([]);
  const [publishQueue, setPublishQueue] = useState<AdminBook[]>([]);
  const [editingBookId, setEditingBookId] = useState<number | null>(null);
  const [message, setMessage] = useState("");
  const [role, setRole] = useState("");
  const [session, setSession] = useState<UploadSession | null>(null);
  const [availableSessions, setAvailableSessions] = useState<UploadSession[]>([]);
  const [step, setStep] = useState(1);
  const [progress, setProgress] = useState(0);
  const [uploading, setUploading] = useState(false);
  const [categories, setCategories] = useState<Category[]>([]);
  const [title, setTitle] = useState("");
  const [authors, setAuthors] = useState("");
  const [language, setLanguage] = useState("");
  const [categoryIds, setCategoryIds] = useState<number[]>([]);
  const [description, setDescription] = useState("");
  const [publicationYear, setPublicationYear] = useState("");
  const [publisher, setPublisher] = useState("");
  const [coverImageUrl, setCoverImageUrl] = useState("");
  const [titleFa, setTitleFa] = useState("");
  const [authorsFa, setAuthorsFa] = useState("");
  const [originalTitle, setOriginalTitle] = useState("");
  const [originalLanguage, setOriginalLanguage] = useState("");
  const [edition, setEdition] = useState("");
  const [isbn10, setIsbn10] = useState("");
  const [isbn13, setIsbn13] = useState("");
  const [pageCount, setPageCount] = useState("");
  const [shortDescription, setShortDescription] = useState("");
  const [keywords, setKeywords] = useState("");
  const [sourceOfPdf, setSourceOfPdf] = useState("");
  const [rightsHolder, setRightsHolder] = useState("");
  const [distributionPermission, setDistributionPermission] = useState("unknown");
  const [permissionSource, setPermissionSource] = useState("");
  const [rightsEvidenceUrl, setRightsEvidenceUrl] = useState("");
  const [licenseName, setLicenseName] = useState("");
  const [coverAsset, setCoverAsset] = useState<BookAssetUpload | null>(null);
  const [rightsEvidenceAssets, setRightsEvidenceAssets] = useState<BookAssetUpload[]>([]);
  const [assetUploading, setAssetUploading] = useState(false);
  const [duplicates, setDuplicates] = useState<Duplicate[]>([]);
  const [saving, setSaving] = useState(false);
  const applyUploadSession = useCallback((saved: UploadSession) => {
    setSession(saved);
    setStep(saved.status === "verified" ? 2 : 1);
    setCoverAsset((saved.assets || []).find(asset => asset.kind === "cover" && asset.status === "verified") || null);
    setRightsEvidenceAssets((saved.assets || []).filter(asset => asset.kind === "rights_evidence" && asset.status === "verified"));
    const meta = saved.metadata || {};
    const legacyTitle = String(meta.title || "");
    const legacyTitleIsPersian = /[\u0600-\u06FF]/.test(legacyTitle);
    setTitle(String(meta.title_en || (!legacyTitleIsPersian ? legacyTitle : "")));
    setTitleFa(String(meta.title_fa || (legacyTitleIsPersian ? legacyTitle : "")));
    const savedAuthors = Array.isArray(meta.authors) ? meta.authors as (string | {name?: string; name_en?: string; name_fa?: string})[] : [];
    setAuthors(savedAuthors.map(author => typeof author === "string" ? (/[\u0600-\u06FF]/.test(author) ? "" : author) : (author.name_en || "")).join(", "));
    setAuthorsFa(savedAuthors.map(author => typeof author === "string" ? (/[\u0600-\u06FF]/.test(author) ? author : "") : (author.name_fa || "")).join(", "));
    setLanguage(String(meta.language || ""));
    setCategoryIds(Array.isArray(meta.category_ids) ? (meta.category_ids as number[]) : []);
    setDescription(String(meta.description || ""));
    setPublicationYear(meta.publication_year ? String(meta.publication_year) : "");
    setPublisher(String(meta.publisher || ""));
    setCoverImageUrl(String(meta.cover_image_url || ""));
    setOriginalTitle(String(meta.original_title || ""));
    setOriginalLanguage(String(meta.original_language || ""));
    setEdition(String(meta.edition || ""));
    setIsbn10(String(meta.isbn10 || ""));
    setIsbn13(String(meta.isbn13 || ""));
    setPageCount(meta.page_count ? String(meta.page_count) : "");
    setShortDescription(String(meta.short_description || ""));
    setKeywords(Array.isArray(meta.keywords) ? (meta.keywords as string[]).join(", ") : "");
    setSourceOfPdf(String(meta.source_of_pdf || ""));
    setRightsHolder(String(meta.rights_holder || ""));
    setDistributionPermission(String(meta.distribution_permission || "unknown"));
    setPermissionSource(String(meta.permission_source || ""));
    setRightsEvidenceUrl(String(meta.rights_evidence_url || ""));
    setLicenseName(String(meta.license_name || ""));
  }, []);

  useEffect(() => {
    currentUser().then(user => {
      if (!["super_admin", "admin", "editor", "moderator"].includes(user.role)) throw new Error("Not authorized");
      setRole(user.role);
      const savedId = window.localStorage.getItem("bargdanesh-book-upload-session");
      const sessionsRequest = ["super_admin", "admin"].includes(user.role)
        ? api<UploadSession[]>("/admin/book-upload-sessions/").then(sessions => {
            setAvailableSessions(sessions);
            const selected = sessions.find(item => String(item.id) === savedId) || sessions[0];
            if (selected) {
              applyUploadSession(selected);
              window.localStorage.setItem("bargdanesh-book-upload-session", String(selected.id));
            } else {
              window.localStorage.removeItem("bargdanesh-book-upload-session");
            }
            return sessions;
          })
        : Promise.resolve([] as UploadSession[]);
      const rightsRequest = user.role === "super_admin" ? api<RightsBook[]>("/admin/rights-review/") : Promise.resolve([] as RightsBook[]);
      const publishRequest = ["super_admin", "admin"].includes(user.role) ? api<AdminBook[]>("/admin/books/") : Promise.resolve([] as AdminBook[]);
      const categoryRequest = api<Category[]>("/categories/");
      return Promise.all([rightsRequest, categoryRequest, publishRequest, sessionsRequest]);
    }).then(([rightsResult, categoryResult, publishResult]) => {
      setRights(rightsResult);
      setCategories(categoryResult);
      setPublishQueue(publishResult);
    }).catch(() => router.replace("/account"));
  }, [router, applyUploadSession]);

  function buildMetadataPayload() {
    const authorNamesEn = authors.trim() ? authors.split(/[,،\n]/).map(value => value.trim()) : [];
    const authorNamesFa = authorsFa.trim() ? authorsFa.split(/[,،\n]/).map(value => value.trim()) : [];
    const authorCount = Math.max(authorNamesEn.length, authorNamesFa.length);
    const canonicalAuthors = Array.from({ length: authorCount }, (_, index) => authorNamesEn[index] || authorNamesFa[index] || "");
    return {
      title: title.trim() || titleFa.trim(), title_en: title.trim(), title_fa: titleFa.trim(),
      authors: canonicalAuthors, authors_en: authorNamesEn, authors_fa: authorNamesFa,
      language, original_title: originalTitle, original_language: originalLanguage,
      category_ids: categoryIds, description, short_description: shortDescription,
      publication_year: publicationYear || null, publisher, edition, isbn10, isbn13,
      page_count: pageCount || null,
      keywords: keywords.split(/[,،\n]/).map(value => value.trim()).filter(Boolean),
      cover_image_url: coverImageUrl, source_of_pdf: sourceOfPdf, rights_holder: rightsHolder,
      distribution_permission: distributionPermission, permission_source: permissionSource,
      rights_evidence_url: rightsEvidenceUrl, license_name: licenseName,
    };
  }
  async function uploadFirstPdf(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;
    if (!file.name.toLowerCase().endsWith(".pdf") || file.type && file.type !== "application/pdf") {
      setMessage(en ? "Please choose a valid PDF file." : "لطفاً یک فایل PDF معتبر انتخاب کنید.");
      return;
    }
    if (file.size <= 0 || file.size > 100 * 1024 * 1024) {
      setMessage(en ? "PDF files must be between 1 byte and 100 MB." : "اندازهٔ فایل PDF باید بین ۱ بایت و ۱۰۰ مگابایت باشد.");
      return;
    }
    setUploading(true); setProgress(0); setMessage("");
    try {
      let activeSession = session;
      if (!activeSession) {
        activeSession = await api<UploadSession>("/admin/book-upload-sessions/", {
          method: "POST", body: JSON.stringify({ filename: file.name, size_bytes: file.size }),
        });
        setSession(activeSession);
        setAvailableSessions(current => [activeSession as UploadSession, ...current.filter(item => item.id !== activeSession?.id)]);
        if (!title.trim() && !titleFa.trim()) {
          const suggested = suggestBookTitleFromPdfFilename(file.name);
          if (suggested.titleFa) setTitleFa(suggested.titleFa);
          else setTitle(suggested.title);
        }
        window.localStorage.setItem("bargdanesh-book-upload-session", String(activeSession.id));
      } else if (activeSession.filename !== file.name || activeSession.size_bytes !== file.size) {
        throw new Error(en ? "Choose the same PDF used to create this upload session, or finish/cancel that session first." : "همان فایل PDF آغازکنندهٔ این نشست را انتخاب کنید.");
      }
      if (activeSession.status === "verified") { setStep(2); return; }
      const ticket = await api<{ upload_url: string }>(`/admin/book-upload-sessions/${activeSession.id}/authorize/`, { method: "POST" });
      await new Promise<void>((resolve, reject) => {
        const xhr = new XMLHttpRequest();
        xhr.open("PUT", ticket.upload_url);
        xhr.setRequestHeader("Content-Type", "application/pdf");
        xhr.upload.onprogress = event => { if (event.lengthComputable) setProgress(Math.round(event.loaded / event.total * 100)); };
        xhr.onload = () => xhr.status >= 200 && xhr.status < 300 ? resolve() : reject(new Error(en ? "Upload to private storage failed. Please retry." : "بارگذاری در فضای خصوصی ناموفق بود. دوباره تلاش کنید."));
        xhr.onerror = () => reject(new Error(en ? "Network error during upload. You can retry this session." : "خطای شبکه هنگام بارگذاری. می‌توانید دوباره تلاش کنید."));
        xhr.onabort = () => reject(new Error(en ? "Upload was interrupted. You can retry." : "بارگذاری متوقف شد. می‌توانید دوباره تلاش کنید."));
        xhr.send(file);
      });
      const verified = await api<UploadSession>(`/admin/book-upload-sessions/${activeSession.id}/verify/`, { method: "POST" });
      setSession(verified); setStep(2); setProgress(100);
      setAvailableSessions(current => current.map(item => item.id === verified.id ? verified : item));
      if (verified.metadata?.page_count) setPageCount(String(verified.metadata.page_count));
      setMessage(en ? "PDF uploaded and integrity-checked successfully." : "فایل PDF با موفقیت بارگذاری و بررسی صحت شد.");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : (en ? "Upload failed." : "بارگذاری ناموفق بود."));
    } finally { setUploading(false); }
  }


  async function uploadBookAsset(file: File, kind: "cover" | "rights_evidence") {
    if (!session) { setMessage(en ? "Upload and verify the PDF before adding assets." : "پیش از افزودن فایل جانبی، PDF را تأیید کنید."); return; }
    const extension = file.name.toLowerCase().split(".").pop();
    const inferredType = extension === "pdf" ? "application/pdf" : extension === "jpg" || extension === "jpeg" ? "image/jpeg" : extension === "png" ? "image/png" : extension === "webp" ? "image/webp" : "";
    const contentType = file.type || inferredType;
    setAssetUploading(true);
    try {
      const ticket = await api<{ public_id: string; upload_url: string }>("/admin/book-upload-sessions/" + session.id + "/assets/authorize/", {
        method: "POST", body: JSON.stringify({ kind, filename: file.name, size_bytes: file.size, content_type: contentType }),
      });
      const uploaded = await fetch(ticket.upload_url, { method: "PUT", headers: { "Content-Type": contentType }, body: file });
      if (!uploaded.ok) throw new Error(en ? "Direct upload to private storage failed." : "بارگذاری مستقیم در فضای خصوصی ناموفق بود.");
      const verified = await api<BookAssetUpload>("/admin/book-upload-sessions/" + session.id + "/assets/" + ticket.public_id + "/verify/", { method: "POST" });
      setSession(current => current ? { ...current, assets: [...(current.assets || []), verified] } : current);
      setAvailableSessions(current => current.map(item => item.id === session.id ? { ...item, assets: [...(item.assets || []), verified] } : item));
      if (kind === "cover") setCoverAsset(verified); else setRightsEvidenceAssets(current => [...current, verified]);
      setMessage(en ? file.name + " uploaded and verified." : file.name + " بارگذاری و تأیید شد.");
    } catch (error) { setMessage(error instanceof Error ? error.message : (en ? "Book asset upload failed." : "بارگذاری فایل جانبی انجام نشد.")); }
    finally { setAssetUploading(false); }
  }

  async function uploadRightsEvidence(event: ChangeEvent<HTMLInputElement>) {
    const files = Array.from(event.target.files || []); event.target.value = "";
    for (const file of files) await uploadBookAsset(file, "rights_evidence");
  }
  async function saveBookDraft() {
    if (!session) return;
    setSaving(true);
    try {
      const result = await api<{ session: UploadSession }>(`/admin/book-upload-sessions/${session.id}/metadata/`, {
        method: "PATCH",
        body: JSON.stringify(buildMetadataPayload()),
      });
      setSession(result.session);
      setAvailableSessions(current => current.map(item => item.id === result.session.id ? result.session : item));
      setMessage(en ? "Draft details saved. You can safely return and continue later." : "پیش‌نویس اطلاعات ذخیره شد؛ می‌توانید بعداً ادامه دهید.");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : (en ? "Could not save draft." : "ذخیرهٔ پیش‌نویس انجام نشد."));
    } finally { setSaving(false); }
  }

  async function saveBookMetadata() {
    if (!session) return;
    setSaving(true);
    try {
      const result = await api<{ session: UploadSession; possible_duplicates: Duplicate[] }>(`/admin/book-upload-sessions/${session.id}/metadata/`, {
        method: "PATCH",
        body: JSON.stringify(buildMetadataPayload()),
      });
      setSession(result.session);
      setAvailableSessions(current => current.map(item => item.id === result.session.id ? result.session : item));
      setDuplicates(result.possible_duplicates); setStep(3);
    } catch (error) {
      setMessage(error instanceof Error ? error.message : (en ? "Could not save book details." : "ذخیرهٔ اطلاعات کتاب انجام نشد."));
    } finally { setSaving(false); }
  }

  async function finishBook() {
    if (!session) return;
    setSaving(true);
    try {
      // Persist the final form state before the atomic backend finalization.
      await api(`/admin/book-upload-sessions/${session.id}/metadata/`, {
        method: "PATCH",
        body: JSON.stringify(buildMetadataPayload()),
      });
      const result = await api<{ book_id: number }> (`/admin/book-upload-sessions/${session.id}/finalize/`, { method: "POST" });
      window.localStorage.removeItem("bargdanesh-book-upload-session");
      setAvailableSessions(current => current.filter(item => item.id !== session.id));
      setSession(null); setStep(1); setTitle(""); setTitleFa(""); setAuthors(""); setAuthorsFa(""); setDescription(""); setCoverAsset(null); setRightsEvidenceAssets([]); setMessage(en ? `Book #${result.book_id} was saved as an unpublished draft and is waiting for rights review.` : `کتاب شمارهٔ ${result.book_id} به‌صورت پیش‌نویس ذخیره شد و در انتظار بررسی حقوق است.`);
      if (role === "super_admin") {
        const updatedRights = await api<RightsBook[]>("/admin/rights-review/");
        const updatedBooks = await api<AdminBook[]>("/admin/books/");
        setRights(updatedRights);
        setPublishQueue(updatedBooks);
      }
    } catch (error) {
      setMessage(error instanceof Error ? error.message : (en ? "Could not finish the book." : "ثبت نهایی کتاب انجام نشد."));
    } finally { setSaving(false); }
  }

  async function discardUploadSession() {
    if (!session || !window.confirm(en ? "Clear this upload session from this browser? Its storage object will be removed later by the expiry cleanup." : "این نشست از مرورگر پاک شود؟ فایل ذخیره‌شده بعداً با پاک‌سازی زمان‌دار حذف می‌شود.")) return;
    window.localStorage.removeItem("bargdanesh-book-upload-session");
    setSession(null); setStep(1); setTitle(""); setTitleFa(""); setAuthors(""); setAuthorsFa(""); setCoverAsset(null); setRightsEvidenceAssets([]); setMessage(en ? "Local session cleared. The server-side session expires automatically." : "نشست محلی پاک شد؛ نشست سرور به‌طور خودکار منقضی می‌شود.");
  }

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
      await api("/admin/rights-review/", { method: "PATCH", body: JSON.stringify({
        book_id: book.id,
        rights_review_status: form.get("rights_review_status"),
        rights_status: form.get("rights_status"),
        distribution_permission: form.get("distribution_permission"),
        permission_source: form.get("permission_source"),
        license_name: form.get("license_name"),
        rights_evidence_url: form.get("rights_evidence_url"),
        rights_review_notes: form.get("rights_review_notes"),
      }) });
      setRights(current => current.filter(item => item.id !== book.id));
      const updatedBooks = await api<AdminBook[]>("/admin/books/");
      setPublishQueue(updatedBooks);
      setMessage(en ? "Rights decision saved." : "تصمیم حقوقی ثبت شد.");
    } catch (error) { setMessage(error instanceof Error ? error.message : (en ? "Could not save the decision." : "تصمیم ثبت نشد.")); }
  }

  async function publishBook(book: AdminBook) {
    try {
      await api("/admin/books/", {
        method: "PATCH",
        body: JSON.stringify({ id: book.id, is_published: true, is_readable: true }),
      });
      setPublishQueue(current => current.map(item => item.id === book.id ? { ...item, is_published: true, is_readable: true } : item));
      setMessage(en ? "Book published and made readable." : "کتاب منتشر شد و امکان خواندن فعال گردید.");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : (en ? "Could not publish this book." : "انتشار کتاب انجام نشد."));
    }
  }

  async function saveReturnedBook(event: FormEvent<HTMLFormElement>, book: AdminBook) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const split = (value: FormDataEntryValue | null) => String(value || "").trim() ? String(value).split(/[,،\n]/).map(item => item.trim()) : [];
    const payload = {
      title_en: String(form.get("title_en") || ""),
      title_fa: String(form.get("title_fa") || ""),
      authors_en: split(form.get("authors_en")),
      authors_fa: split(form.get("authors_fa")),
      language: String(form.get("language") || book.language),
      original_title: String(form.get("original_title") || ""),
      original_language: String(form.get("original_language") || ""),
      publication_year: String(form.get("publication_year") || "") || null,
      publisher: String(form.get("publisher") || ""),
      edition: String(form.get("edition") || ""),
      isbn10: String(form.get("isbn10") || ""),
      isbn13: String(form.get("isbn13") || ""),
      page_count: String(form.get("page_count") || "") || null,
      short_description: String(form.get("short_description") || ""),
      description: String(form.get("description") || ""),
      keywords: split(form.get("keywords")),
      category_ids: form.getAll("category_ids").map(Number),
      cover_image_url: String(form.get("cover_image_url") || ""),
      source_of_pdf: String(form.get("source_of_pdf") || ""),
      rights_holder: String(form.get("rights_holder") || ""),
      distribution_permission: String(form.get("distribution_permission") || "unknown"),
      permission_source: String(form.get("permission_source") || ""),
      rights_evidence_url: String(form.get("rights_evidence_url") || ""),
      license_name: String(form.get("license_name") || ""),
    };
    try {
      await api("/admin/books/" + book.id + "/metadata/", { method: "PATCH", body: JSON.stringify(payload) });
      const refreshed = await api<AdminBook[]>("/admin/books/");
      setPublishQueue(refreshed);
      setEditingBookId(null);
      setMessage(en ? "Book details updated and resubmitted for rights review." : "اطلاعات کتاب به‌روزرسانی و برای بررسی حقوق دوباره ارسال شد.");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : (en ? "Could not update book details." : "به‌روزرسانی اطلاعات کتاب انجام نشد."));
    }
  }

  return <section className="admin-page container">
    <p className="eyebrow">{en ? "Bulk import and rights" : "ورود گروهی و حقوق"}</p>
    <h1>{en ? "Secure book uploads" : "بارگذاری امن کتاب‌ها"}</h1>
    <p className="admin-intro">{en ? "PDF files are uploaded directly from your browser to private object storage using a short-lived upload permission. They do not pass through the application server." : "PDFها از مرورگر با مجوز کوتاه‌مدت مستقیماً به فضای ذخیره‌سازی خصوصی فرستاده می‌شوند و از سرور برنامه عبور نمی‌کنند."}</p>
    <div className="admin-main-actions"><Link className="button secondary" href="/admin">{en ? "Back to dashboard" : "بازگشت به داشبورد"}</Link></div>
    {message && <p className="form-message" role="status">{message}</p>}

    {["super_admin", "admin"].includes(role) && <section className="upload-panel" dir={en ? "ltr" : "rtl"}>
      <h2>{en ? "New book — guided upload" : "کتاب جدید — بارگذاری مرحله‌ای"}</h2>
      <p>{en ? "Upload the PDF first. Add its details after the file is safely verified." : "ابتدا فایل PDF را بارگذاری کنید؛ پس از تأیید صحت فایل، اطلاعات کتاب را وارد کنید."}</p>
      {availableSessions.some(item => item.id !== session?.id) && <div className="upload-session-list">
        <h3>{en ? "Other unfinished uploads (available on your other devices too)" : "بارگذاری‌های ناتمام دیگر (در دستگاه‌های دیگر شما نیز موجود است)"}</h3>
        {availableSessions.filter(item => item.id !== session?.id).map(item => (
          <button type="button" className="button secondary" key={item.id} onClick={() => {
            applyUploadSession(item);
            window.localStorage.setItem("bargdanesh-book-upload-session", String(item.id));
          }}>{item.filename} · {item.status}</button>
        ))}
      </div>}
      <div className="admin-main-actions" aria-label={en ? "Upload steps" : "مراحل بارگذاری"}>
        <span className="button secondary">{step >= 1 ? "1 ✓ " : "1"} {en ? "PDF" : "فایل PDF"}</span>
        <span className="button secondary">{step >= 2 ? "2 ✓ " : "2"} {en ? "Details" : "اطلاعات"}</span>
        <span className="button secondary">{step >= 3 ? "3 ✓ " : "3"} {en ? "Review" : "بازبینی"}</span>
      </div>
      {step === 1 && <div>
        <h3>{en ? "Step 1 — Upload your book" : "مرحلهٔ ۱ — بارگذاری کتاب"}</h3>
        <p>{en ? "PDF only · Maximum 100 MB. Your browser uploads directly to private storage." : "فقط PDF · حداکثر ۱۰۰ مگابایت. مرورگر فایل را مستقیماً به فضای خصوصی می‌فرستد."}</p>
        {session && <p>{en ? "Saved session" : "نشست ذخیره‌شده"}: {session.filename} · {session.status}</p>}
        <label className="file-button">{session ? (en ? "Choose the same PDF to resume/retry" : "برای ادامه یا تلاش دوباره همان PDF را انتخاب کنید") : (en ? "Choose PDF" : "انتخاب فایل PDF")}
          <input type="file" accept="application/pdf,.pdf" disabled={uploading} onChange={uploadFirstPdf} />
        </label>
        {uploading && <div><progress max="100" value={progress} /> <span>{progress}%</span><p>{en ? "Uploading and verifying…" : "در حال بارگذاری و بررسی صحت…"}</p></div>}
        {session?.status === "verified" && <button type="button" onClick={() => setStep(2)}>{en ? "Continue to book details" : "ادامه به اطلاعات کتاب"}</button>}
        {session && <button type="button" className="button secondary" onClick={discardUploadSession}>{en ? "Clear this session" : "پاک‌کردن این نشست"}</button>}
      </div>}
      {step === 2 && <div>
        <h3>{en ? "Step 2 — Add book information" : "مرحلهٔ ۲ — افزودن اطلاعات کتاب"}</h3>
        <p>{en ? "PDF verified" : "فایل PDF تأیید شده"} · {session?.filename} · {session ? (session.size_bytes / 1024 / 1024).toFixed(1) : ""} MB</p>
        <label>{en ? "English book title" : "عنوان انگلیسی کتاب"}<input value={title} onChange={event => setTitle(event.target.value)} maxLength={500} /></label>
        <label>{en ? "Persian book title" : "عنوان فارسی کتاب"}<input value={titleFa} onChange={event => setTitleFa(event.target.value)} maxLength={500} dir="rtl" /></label>
        <label>{en ? "Author name(s) in English" : "نام نویسنده به انگلیسی"}<input value={authors} onChange={event => setAuthors(event.target.value)} placeholder={en ? "Separate multiple authors with commas" : "نام‌ها را با ویرگول جدا کنید"} /></label>
        <label>{en ? "Author name(s) in Persian" : "نام نویسنده به فارسی"}<input value={authorsFa} onChange={event => setAuthorsFa(event.target.value)} dir="rtl" placeholder="نام نویسنده" /></label>
        <label>{en ? "Language *" : "زبان *"}<select required value={language} onChange={event => setLanguage(event.target.value)}><option value="">{en ? "Choose one language" : "یک زبان انتخاب کنید"}</option><option value="fa">{en ? "Persian / Dari" : "فارسی / دری"}</option><option value="en">English</option><option value="ar">Arabic</option><option value="multi">{en ? "Multilingual" : "چندزبانه"}</option><option value="other">{en ? "Other" : "سایر"}</option></select></label>
        <fieldset className="admin-category-picker">
          <legend>{en ? "Categories" : "دسته‌بندی‌ها"}</legend>
          <p>{en ? "Choose all categories that apply." : "همهٔ دسته‌بندی‌های مرتبط را انتخاب کنید."}</p>
          <div className="admin-category-options">
            {categories.map(category => {
              const selected = categoryIds.includes(category.id);
              return <label className={selected ? "selected" : ""} key={category.id}>
                <input type="checkbox" checked={selected} onChange={() => setCategoryIds(current => selected ? current.filter(id => id !== category.id) : [...current, category.id])} />
                <span>{en ? (category.name_en || category.name) : (category.name_fa || category.name)}</span>
              </label>;
            })}
          </div>
        </fieldset>
        <label>{en ? "Original title" : "عنوان اصلی"}<input value={originalTitle} onChange={event => setOriginalTitle(event.target.value)} maxLength={500} /></label>
        <label>{en ? "Original language" : "زبان اصلی"}<select value={originalLanguage} onChange={event => setOriginalLanguage(event.target.value)}><option value="">{en ? "Not specified" : "مشخص نشده"}</option><option value="en">English</option><option value="fa">{en ? "Persian / Dari" : "فارسی / دری"}</option><option value="ar">Arabic</option><option value="multi">{en ? "Multilingual" : "چندزبانه"}</option><option value="other">{en ? "Other" : "سایر"}</option></select></label>
        <label>{en ? "Publication year" : "سال انتشار"}<input type="number" min="1000" max={new Date().getFullYear() + 1} value={publicationYear} onChange={event => setPublicationYear(event.target.value)} /></label>
        <label>{en ? "Publisher" : "ناشر"}<input value={publisher} onChange={event => setPublisher(event.target.value)} maxLength={255} /></label>
        <label>{en ? "Edition" : "ویرایش"}<input value={edition} onChange={event => setEdition(event.target.value)} maxLength={120} /></label>
        <label>ISBN-10<input value={isbn10} onChange={event => setIsbn10(event.target.value)} maxLength={13} /></label>
        <label>ISBN-13<input value={isbn13} onChange={event => setIsbn13(event.target.value)} maxLength={17} /></label>
        <label>{en ? "Number of pages (optional)" : "تعداد صفحات"}<input type="number" min="1" max="1000000" value={pageCount} onChange={event => setPageCount(event.target.value)} /></label>
        <label>{en ? "Short description" : "توضیح کوتاه"}<textarea value={shortDescription} onChange={event => setShortDescription(event.target.value)} rows={2} maxLength={1000} /></label>
        <label>{en ? "Full description" : "توضیحات کامل"}<textarea value={description} onChange={event => setDescription(event.target.value)} rows={4} maxLength={20000} /></label>
        <label>{en ? "Keywords (comma-separated)" : "کلیدواژه‌ها (با ویرگول جدا شوند)"}<input value={keywords} onChange={event => setKeywords(event.target.value)} /></label>
        <label>{en ? "PDF source" : "منبع فایل PDF"}<input value={sourceOfPdf} onChange={event => setSourceOfPdf(event.target.value)} maxLength={500} placeholder={en ? "Publisher, author, institution, or URL" : "ناشر، نویسنده، مؤسسه یا نشانی"}/></label>
        <label>{en ? "Copyright / rights holder" : "صاحب حق نشر"}<input value={rightsHolder} onChange={event => setRightsHolder(event.target.value)} maxLength={500} /></label>
        <label>{en ? "Distribution permission" : "وضعیت اجازه توزیع"}<select value={distributionPermission} onChange={event => setDistributionPermission(event.target.value)}><option value="unknown">{en ? "Unknown" : "نامشخص"}</option><option value="pending">{en ? "Pending" : "در انتظار"}</option><option value="granted">{en ? "Granted" : "داده شده"}</option><option value="not_granted">{en ? "Not granted" : "داده نشده"}</option><option value="not_required">{en ? "Not required (evidence needed)" : "نیاز نیست (مدرک لازم است)"}</option></select></label>
        <label>{en ? "Licence name (e.g. CC BY 4.0)" : "نام مجوز (مثلاً CC BY 4.0)"}<input value={licenseName} onChange={event => setLicenseName(event.target.value)} maxLength={255} /></label>
        <label>{en ? "Permission / licence source" : "منبع اجازه یا مجوز"}<input value={permissionSource} onChange={event => setPermissionSource(event.target.value)} maxLength={500} /></label>
        <label>{en ? "Rights evidence URL" : "نشانی مدرک حقوق نشر"}<input type="url" value={rightsEvidenceUrl} onChange={event => setRightsEvidenceUrl(event.target.value)} placeholder="https://…" /></label>
        <label>{en ? "Upload cover image (JPG, PNG, WebP · max 10 MB)" : "بارگذاری تصویر جلد (JPG، PNG، WebP · حداکثر ۱۰ مگابایت)"}
          <input type="file" accept="image/jpeg,image/png,image/webp" disabled={assetUploading || !!coverAsset} onChange={event => { const file = event.target.files?.[0]; event.target.value = ""; if (file) void uploadBookAsset(file, "cover"); }} />
        </label>
        {coverAsset && <p>{en ? "Verified cover" : "جلد تأییدشده"}: {coverAsset.filename}</p>}
        <label>{en ? "Or cover image URL (optional fallback)" : "یا نشانی تصویر جلد (اختیاری)"}<input type="url" value={coverImageUrl} onChange={event => setCoverImageUrl(event.target.value)} placeholder="https://…" /></label>
        <label>{en ? "Upload rights evidence (PDF/JPG/PNG/WebP · max 10 MB each)" : "بارگذاری مدرک حقوق نشر (PDF/JPG/PNG/WebP · حداکثر ۱۰ مگابایت)"}
          <input type="file" accept="application/pdf,image/jpeg,image/png,image/webp" multiple disabled={assetUploading || rightsEvidenceAssets.length >= 5} onChange={uploadRightsEvidence} />
        </label>
        {rightsEvidenceAssets.map(asset => <p key={asset.public_id}>{en ? "Verified evidence" : "مدرک تأییدشده"}: {asset.filename}</p>)}
        <p>{en ? "Metadata suggestions must be checked by the administrator. The filename is not treated as verified book metadata." : "اطلاعات کتاب باید توسط مدیر بررسی شود؛ نام فایل به‌عنوان اطلاعات تأییدشده در نظر گرفته نمی‌شود."}</p>
        <button type="button" className="button secondary" disabled={saving} onClick={saveBookDraft}>{en ? "Save draft and continue later" : "ذخیرهٔ پیش‌نویس و ادامه در آینده"}</button>
        <button type="button" disabled={saving || !(title.trim() || titleFa.trim()) || !(authors.trim() || authorsFa.trim())} onClick={saveBookMetadata}>{saving ? (en ? "Saving…" : "در حال ذخیره…") : (en ? "Save details and review" : "ذخیره و بازبینی")}</button>
        <button type="button" className="button secondary" onClick={() => setStep(1)}>{en ? "Back" : "بازگشت"}</button>
      </div>}
      {step === 3 && <div>
        <h3>{en ? "Step 3 — Review and finish" : "مرحلهٔ ۳ — بازبینی و ثبت نهایی"}</h3>
        <p><strong>{en ? "PDF" : "فایل PDF"}:</strong> {session?.filename} · {session?.sha256.slice(0, 16)}…</p>
        <p><strong>{en ? "English title" : "عنوان انگلیسی"}:</strong> {title || "—"}</p>
        <p><strong>{en ? "Persian title" : "عنوان فارسی"}:</strong> {titleFa || "—"}</p>
        <p><strong>{en ? "Authors (English)" : "نویسندگان (انگلیسی)"}:</strong> {authors || "—"}</p>
        <p><strong>{en ? "Authors (Persian)" : "نویسندگان (فارسی)"}:</strong> {authorsFa || "—"}</p>
        <p><strong>{en ? "Language" : "زبان"}:</strong> {language}</p>
        <p><strong>{en ? "Publication year" : "سال انتشار"}:</strong> {publicationYear || "—"}</p>
        <p><strong>{en ? "Publisher" : "ناشر"}:</strong> {publisher || "—"}</p>
        <p>{en ? "This book will remain unpublished, with unknown rights and pending review. It cannot be read or downloaded until an authorized rights review approves distribution." : "کتاب منتشرنشده و با وضعیت حقوق نامشخص و در انتظار بررسی ثبت می‌شود. تا تأیید حقوق توزیع، خواندن یا دانلود آن ممکن نیست."}</p>
        {duplicates.length > 0 && <div role="alert"><strong>{en ? "Possible duplicate books — please check:" : "کتاب‌های احتمالا تکراری — لطفاً بررسی کنید:"}</strong>{duplicates.map(item => <p key={item.id}>#{item.id} · {item.title}</p>)}</div>}
        <button type="button" disabled={saving} onClick={finishBook}>{saving ? (en ? "Finishing…" : "در حال ثبت…") : (en ? "Finish and save unpublished book" : "ثبت کتاب به‌صورت منتشرنشده")}</button>
        <button type="button" className="button secondary" onClick={() => setStep(2)}>{en ? "Edit details" : "ویرایش اطلاعات"}</button>
      </div>}
    </section>}

    {["super_admin", "admin", "editor"].includes(role) && <section className="upload-panel"><h2>{en ? "1. Import metadata" : "۱. ورود اطلاعات کتاب"}</h2><p>{en ? "Required CSV columns:" : "ستون‌های لازم:"} <code>filename,title,author,language</code>.</p><input type="file" accept=".csv,text/csv" onChange={importCsv} />
      {batch && <><p>{en ? "Summary" : "خلاصه"}: {Object.entries(batch.summary).map(([status, count]) => `${status}: ${count}`).join(" · ")}</p><div className="admin-table"><table><thead><tr><th>{en ? "Row" : "ردیف"}</th><th>PDF</th><th>{en ? "Status" : "وضعیت"}</th><th>{en ? "Action" : "عمل"}</th></tr></thead><tbody>{batch.items.map(item => <tr key={item.id}><td>{item.row_number}</td><td>{item.filename}</td><td>{item.error_message || item.status}</td><td>{item.status === "ready" ? <button type="button" onClick={() => createBook(item)}>{en ? "Create book" : "ساخت کتاب"}</button> : item.book ? <label className="file-button">{en ? "Choose PDF" : "انتخاب PDF"}<input type="file" accept="application/pdf,.pdf" onChange={event => uploadPdf(event, item)} /></label> : "—"}</td></tr>)}</tbody></table></div></>}
    </section>}
    {role === "super_admin" && <section className="upload-panel"><h2>{en ? "2. Copyright review" : "۲. بررسی حقوق نشر"}</h2>
      {rights.length ? rights.map(book => <form key={book.id} className="rights-card" onSubmit={event => approve(event, book)}>
        <div><strong>{book.title}</strong><p>{book.authors.map(author => en ? (author.name_en || author.name) : (author.name_fa || author.name)).join(en ? ", " : "، ")}</p><p>{book.has_verified_file ? (en ? "Private file verified" : "فایل خصوصی تأیید شده") : (en ? "No verified file" : "فایل تأییدشده ندارد")}</p>{book.evidence_files?.map(file => <p key={file.public_id}><a href={file.download_url}>{file.filename}</a> · {(file.size_bytes / 1024).toFixed(0)} KB</p>)}</div>
        <label>{en ? "Copyright status" : "وضعیت حقوق نشر"}<select name="rights_status" defaultValue={book.rights_status}><option value="unknown">{en ? "Unknown" : "نامشخص"}</option><option value="public_domain">{en ? "Public domain" : "مالکیت عمومی"}</option><option value="open_access">{en ? "Open access" : "دسترسی باز"}</option><option value="creative_commons">Creative Commons</option><option value="permission_granted">{en ? "Explicit permission" : "اجازهٔ صریح"}</option><option value="restricted">{en ? "Restricted" : "محدود"}</option></select></label>
        <label>{en ? "Distribution permission" : "اجازهٔ توزیع"}<select name="distribution_permission" defaultValue={book.distribution_permission}><option value="unknown">{en ? "Unknown permission" : "اجازه نامشخص"}</option><option value="pending">{en ? "Permission pending" : "اجازه در انتظار"}</option><option value="granted">{en ? "Permission granted" : "اجازه داده شده"}</option><option value="not_granted">{en ? "Not granted" : "اجازه داده نشده"}</option><option value="not_required">{en ? "Not required" : "نیاز نیست"}</option></select></label>
        <label>{en ? "Licence name" : "نام مجوز"}<input name="license_name" placeholder={en ? "Licence name (e.g. CC BY 4.0)" : "نام مجوز"} defaultValue={book.license_name} /></label>
        <label>{en ? "Licence or permission source" : "منبع مجوز یا اجازه"}<input name="permission_source" placeholder={en ? "Licence / permission source" : "منبع مجوز یا اجازه"} defaultValue={book.permission_source} /></label>
        <label>{en ? "Rights evidence URL" : "نشانی مدرک حقوق"}<input name="rights_evidence_url" type="url" placeholder={en ? "Rights evidence URL" : "نشانی مدرک حقوق"} defaultValue={book.rights_evidence_url} /></label>
        <label>{en ? "Internal review notes" : "یادداشت داخلی بررسی"}<textarea name="rights_review_notes" placeholder={en ? "Internal review notes" : "یادداشت داخلی بررسی"} defaultValue={book.rights_review_notes} /></label>
        <label>{en ? "Review decision" : "تصمیم بررسی"}<select name="rights_review_status" defaultValue="needs_information"><option value="approved">{en ? "Approve" : "تأیید"}</option><option value="rejected">{en ? "Reject" : "رد"}</option><option value="needs_information">{en ? "Needs information" : "نیازمند اطلاعات بیشتر"}</option></select></label>
        <button>{en ? "Save decision" : "ثبت تصمیم"}</button>
      </form>) : <p>{en ? "No books are waiting for rights review." : "موردی برای بررسی حقوق وجود ندارد."}</p>}
    </section>}
    {["super_admin", "admin"].includes(role) && <section className="upload-panel">
      <h2>{en ? "Books returned for more information" : "کتاب‌های برگشت‌خورده برای تکمیل اطلاعات"}</h2>
      {publishQueue.filter(book => !book.is_published && ["needs_information", "rejected"].includes(book.rights_review_status)).length
        ? publishQueue.filter(book => !book.is_published && ["needs_information", "rejected"].includes(book.rights_review_status)).map(book => (
          <div className="rights-card" key={book.id}>
            <strong>{en ? (book.title_en || book.title) : (book.title_fa || book.title)}</strong>
            <p>{book.rights_review_notes || (en ? "The reviewer requested changes." : "بازبین درخواست تکمیل اطلاعات کرده است.")}</p>
            <button type="button" className="button secondary" onClick={() => setEditingBookId(editingBookId === book.id ? null : book.id)}>
              {editingBookId === book.id ? (en ? "Close editor" : "بستن ویرایشگر") : (en ? "Edit and resubmit" : "ویرایش و ارسال دوباره")}
            </button>
            {editingBookId === book.id && <form className="book-edit-form" onSubmit={event => saveReturnedBook(event, book)}>
              <label>{en ? "English title" : "عنوان انگلیسی"}<input name="title_en" defaultValue={book.title_en} /></label>
              <label>{en ? "Persian title" : "عنوان فارسی"}<input name="title_fa" defaultValue={book.title_fa} dir="rtl" /></label>
              <label>{en ? "Authors in English (comma-separated)" : "نویسندگان انگلیسی"}<input name="authors_en" defaultValue={book.authors.map(author => author.name_en || author.name).join(", ")} /></label>
              <label>{en ? "Authors in Persian (comma-separated)" : "نویسندگان فارسی"}<input name="authors_fa" defaultValue={book.authors.map(author => author.name_fa || "").join(", ")} dir="rtl" /></label>
              <label>{en ? "Book language" : "زبان کتاب"}<select name="language" defaultValue={book.language}><option value="fa">Persian / Dari</option><option value="en">English</option><option value="ar">Arabic</option><option value="multi">Multilingual</option><option value="other">Other</option></select></label>
              <label>{en ? "Original title" : "عنوان اصلی"}<input name="original_title" defaultValue={book.original_title} /></label>
              <label>{en ? "Original language" : "زبان اصلی"}<select name="original_language" defaultValue={book.original_language || ""}><option value="">{en ? "Not specified" : "مشخص نشده"}</option><option value="en">English</option><option value="fa">Persian / Dari</option><option value="ar">Arabic</option><option value="multi">Multilingual</option><option value="other">Other</option></select></label>
              <label>{en ? "Publication year" : "سال انتشار"}<input name="publication_year" type="number" defaultValue={book.publication_year || ""} /></label>
              <label>{en ? "Publisher" : "ناشر"}<input name="publisher" defaultValue={book.publisher} /></label>
              <label>{en ? "Edition" : "ویرایش"}<input name="edition" defaultValue={book.edition} /></label>
              <label>ISBN-10<input name="isbn10" defaultValue={book.isbn10} /></label>
              <label>ISBN-13<input name="isbn13" defaultValue={book.isbn13} /></label>
              <label>{en ? "Page count" : "تعداد صفحات"}<input name="page_count" type="number" defaultValue={book.page_count || ""} /></label>
              <label>{en ? "Short description" : "توضیح کوتاه"}<textarea name="short_description" defaultValue={book.short_description} /></label>
              <label>{en ? "Full description" : "توضیحات کامل"}<textarea name="description" defaultValue={book.description} /></label>
              <label>{en ? "Keywords (comma-separated)" : "کلیدواژه‌ها"}<input name="keywords" defaultValue={(book.keywords || []).join(", ")} /></label>
              <fieldset><legend>{en ? "Categories" : "دسته‌بندی‌ها"}</legend>
                {categories.map(category => <label key={category.id}><input type="checkbox" name="category_ids" value={category.id} defaultChecked={book.categories.some(item => item.id === category.id)} /> {(en ? (category.name_en || category.name) : (category.name_fa || category.name))}</label>)}
              </fieldset>
              <label>{en ? "Cover image URL (optional)" : "نشانی جلد"}<input name="cover_image_url" defaultValue={book.cover_image_url} /></label>
              <label>{en ? "PDF source" : "منبع PDF"}<input name="source_of_pdf" defaultValue={book.source_of_pdf} /></label>
              <label>{en ? "Rights holder" : "صاحب حق نشر"}<input name="rights_holder" defaultValue={book.rights_holder} /></label>
              <label>{en ? "Distribution permission" : "اجازه توزیع"}<select name="distribution_permission" defaultValue={book.distribution_permission}><option value="unknown">Unknown</option><option value="pending">Pending</option><option value="granted">Granted</option><option value="not_granted">Not granted</option><option value="not_required">Not required</option></select></label>
              <label>{en ? "Permission source" : "منبع اجازه"}<input name="permission_source" defaultValue={book.permission_source} /></label>
              <label>{en ? "Rights evidence URL" : "نشانی مدرک حقوق"}<input name="rights_evidence_url" defaultValue={book.rights_evidence_url} /></label>
              <label>{en ? "Licence name" : "نام مجوز"}<input name="license_name" defaultValue={book.license_name} /></label>
              <button type="submit">{en ? "Save changes and resubmit" : "ذخیره و ارسال برای بررسی"}</button>
            </form>}
          </div>
        ))
        : <p>{en ? "No books currently need metadata changes." : "در حال حاضر کتابی برای تکمیل اطلاعات وجود ندارد."}</p>}
    </section>}
    {role === "super_admin" && <section className="upload-panel">
      <h2>{en ? "3. Approved books ready to publish" : "۳. کتاب‌های تأییدشده برای انتشار"}</h2>
      {publishQueue.filter(book => !book.is_published && book.rights_review_status === "approved" && book.has_verified_file).length
        ? publishQueue.filter(book => !book.is_published && book.rights_review_status === "approved" && book.has_verified_file).map(book => (
          <div className="rights-card" key={book.id}>
            <strong>{en ? (book.title_en || book.title) : (book.title_fa || book.title)}</strong>
            <p>{en ? "Rights approved · PDF verified" : "حقوق تأیید شده · فایل PDF تأیید شده"}</p>
            <button type="button" onClick={() => publishBook(book)}>{en ? "Publish and enable reading" : "انتشار و فعال‌سازی خواندن"}</button>
          </div>
        ))
        : <p>{en ? "No approved unpublished books are ready to publish." : "کتاب تأییدشده‌ای برای انتشار وجود ندارد."}</p>}
    </section>}
  </section>;
}
