"use client";

import { useState } from "react";
import { api } from "@/lib/auth";
import { useLocale } from "@/i18n/locale-context";

type DownloadResponse = { signed_url: string; detail: string };

export function BookDownloadButton({ slug }: Readonly<{ slug: string }>) {
  const en = useLocale() === "en";
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function download() {
    setBusy(true);
    setError("");
    try {
      const result = await api<DownloadResponse>(`/library/download/${encodeURIComponent(slug)}/`, { method: "POST" });
      // The backend records the event only after it successfully issues this
      // short-lived signed URL. The PDF itself remains in private object storage.
      window.location.assign(result.signed_url);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : (en ? "The download could not be prepared." : "آماده‌سازی دانلود انجام نشد."));
    } finally {
      setBusy(false);
    }
  }

  return <div className="book-download-action">
    <button className="button secondary" type="button" disabled={busy} onClick={() => void download()}>
      {busy ? (en ? "Preparing download…" : "در حال آماده‌سازی دانلود…") : (en ? "Download PDF" : "دانلود PDF")}
    </button>
    {error && <p role="alert" className="form-error">{error}</p>}
  </div>;
}
