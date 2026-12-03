"use client";

import { FormEvent, useState } from "react";
import { api } from "@/lib/auth";

export default function PasswordResetPage() {
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setMessage("");
    setError("");
    setPending(true);
    const email = new FormData(event.currentTarget).get("email");

    try {
      await api("/auth/password/reset/", {
        method: "POST",
        body: JSON.stringify({ email }),
      });
      setMessage(
        "اگر حسابی با این ایمیل وجود داشته باشد، راهنمای بازیابی ارسال خواهد شد.",
      );
    } catch (reason) {
      setError(
        reason instanceof Error
          ? reason.message
          : "ارسال راهنمای بازیابی انجام نشد.",
      );
    } finally {
      setPending(false);
    }
  }

  return (
    <section className="auth-page container">
      <div className="auth-card">
        <p className="eyebrow">بازیابی گذرواژه</p>
        <h1>دسترسی به حساب</h1>
        <form onSubmit={submit}>
          <label>
            ایمیل
            <input
              name="email"
              type="email"
              required
              autoComplete="email"
            />
          </label>
          <button className="button primary" disabled={pending}>
            {pending ? "لطفاً صبر کنید…" : "ارسال راهنما"}
          </button>
        </form>
        {error && <p className="form-error" role="alert">{error}</p>}
        {message && <p role="status">{message}</p>}
      </div>
    </section>
  );
}
