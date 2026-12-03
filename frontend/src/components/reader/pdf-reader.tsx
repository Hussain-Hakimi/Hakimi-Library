"use client";

import { useEffect, useState } from "react";
import { ApiError, api } from "@/lib/auth";

type StartResponse = {
  signed_url: string | null;
  detail: string;
  progress: {
    current_page: number;
    total_pages: number | null;
    percent_complete: string;
  };
};

function accessError(reason: unknown): string {
  if (reason instanceof ApiError && [401, 403].includes(reason.status)) {
    return "برای خواندن این کتاب باید وارد حساب خود شوید و مجوز دسترسی داشته باشید.";
  }
  return reason instanceof Error ? reason.message : "آماده‌سازی کتاب انجام نشد.";
}

export function PdfReader({ slug }: Readonly<{ slug: string }>) {
  const [session, setSession] = useState<StartResponse | null>(null);
  const [error, setError] = useState("");
  const [progressError, setProgressError] = useState("");
  const [page, setPage] = useState(1);
  const [zoom, setZoom] = useState(100);

  useEffect(() => {
    let active = true;
    api<StartResponse>(`/library/read/${slug}/`, { method: "POST" })
      .then((result) => {
        if (!active) return;
        setSession(result);
        setPage(result.progress.current_page);
      })
      .catch((reason: unknown) => {
        if (active) setError(accessError(reason));
      });

    return () => {
      active = false;
    };
  }, [slug]);

  async function recordProgress(nextPage: number) {
    setPage(nextPage);
    setProgressError("");
    try {
      await api(`/library/progress/${slug}/`, {
        method: "PATCH",
        body: JSON.stringify({ current_page: nextPage }),
      });
    } catch (reason) {
      setProgressError(
        reason instanceof Error
          ? reason.message
          : "ذخیرهٔ پیشرفت مطالعه انجام نشد.",
      );
    }
  }

  if (error) return <p className="reader-message" role="alert">{error}</p>;
  if (!session) {
    return <p className="reader-message">در حال آماده‌سازی محیط مطالعه…</p>;
  }
  if (!session.signed_url) {
    return (
      <div className="reader-message">
        <h2>فایل مطالعه هنوز آماده نیست</h2>
        <p>{session.detail}</p>
      </div>
    );
  }

  return (
    <div className="reader">
      <div className="reader-toolbar">
        <button onClick={() => recordProgress(Math.max(1, page - 1))}>
          صفحهٔ پیشین
        </button>
        <span>صفحه {page}</span>
        <button onClick={() => recordProgress(page + 1)}>صفحهٔ بعدی</button>
        <button onClick={() => setZoom(Math.max(70, zoom - 10))}>−</button>
        <span>{zoom}%</span>
        <button onClick={() => setZoom(Math.min(150, zoom + 10))}>+</button>
      </div>
      {progressError && <p role="alert">{progressError}</p>}
      <iframe
        title="PDF reader"
        src={`${session.signed_url}#page=${page}&zoom=${zoom}`}
      />
    </div>
  );
}
