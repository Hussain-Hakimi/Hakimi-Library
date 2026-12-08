"use client";
import { FormEvent, useState } from "react";
import { api } from "@/lib/auth";
import { useLocale } from "@/i18n/locale-context";

export default function PasswordResetPage() {
  const en = useLocale() === "en";
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setMessage(""); setError(""); setPending(true);
    const email = new FormData(event.currentTarget).get("email");
    try {
      await api("/auth/password/reset/", { method: "POST", body: JSON.stringify({ email }) });
      setMessage(en ? "If an account exists for this email, reset instructions will be sent." : "اگر حسابی با این ایمیل وجود داشته باشد، راهنمای بازیابی ارسال خواهد شد.");
    } catch (reason) { setError(reason instanceof Error ? reason.message : (en ? "Could not send reset instructions." : "ارسال راهنمای بازیابی انجام نشد.")); }
    finally { setPending(false); }
  }
  return <section className="auth-page container"><div className="auth-card">
    <p className="eyebrow">{en ? "Password recovery" : "بازیابی گذرواژه"}</p><h1>{en ? "Recover your account" : "دسترسی به حساب"}</h1>
    <form onSubmit={submit}><label>{en ? "Email" : "ایمیل"}<input name="email" type="email" required autoComplete="email" /></label><button className="button primary" disabled={pending}>{pending ? (en ? "Please wait…" : "لطفاً صبر کنید…") : (en ? "Send instructions" : "ارسال راهنما")}</button></form>
    {error && <p className="form-error" role="alert">{error}</p>}{message && <p role="status">{message}</p>}
  </div></section>;
}
