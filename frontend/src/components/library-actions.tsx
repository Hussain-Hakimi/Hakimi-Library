"use client";
import { usePathname, useRouter } from "next/navigation";
import { useState } from "react";
import { ApiError, api } from "@/lib/auth";
import { useLocale } from "@/i18n/locale-context";

export function FavoriteButton({ slug }: Readonly<{ slug: string }>) {
  const en = useLocale() === "en";
  const router = useRouter();
  const pathname = usePathname();
  const [saved, setSaved] = useState(false);
  const [message, setMessage] = useState("");
  const [loginRequired, setLoginRequired] = useState(false);
  async function save() {
    try { await api("/library/favorites/", { method: "POST", body: JSON.stringify({ slug }) }); setSaved(true); setMessage(""); }
    catch (reason) {
      if (reason instanceof ApiError && [401,403].includes(reason.status)) { setLoginRequired(true); setMessage(en ? "Sign in to add this book to your library." : "برای افزودن به کتابخانه، وارد حساب خود شوید."); }
      else { setLoginRequired(false); setMessage(reason instanceof Error ? reason.message : (en ? "Could not add book." : "افزودن کتاب انجام نشد.")); }
    }
  }
  return <div className="favorite-action"><button type="button" onClick={save} className="button secondary" disabled={saved}>{saved ? (en ? "Saved" : "ذخیره شد") : (en ? "Add to library" : "افزودن به کتابخانه")}</button>{message && (loginRequired ? <button className="login-prompt" onClick={() => router.push("/login?next=" + encodeURIComponent(pathname || "/library"))}>{message}</button> : <p className="form-error" role="alert">{message}</p>)}</div>;
}
