"use client";

import { FormEvent, useState } from "react";
import { api } from "@/lib/auth";

export default function PasswordResetPage() { const [message, setMessage] = useState(""); async function submit(event: FormEvent<HTMLFormElement>) { event.preventDefault(); const email = new FormData(event.currentTarget).get("email"); await api("/auth/password/reset/", { method: "POST", body: JSON.stringify({ email }) }); setMessage("اگر حسابی با این ایمیل وجود داشته باشد، راهنمای بازیابی ارسال خواهد شد."); } return <section className="auth-page container"><div className="auth-card"><p className="eyebrow">بازیابی گذرواژه</p><h1>دسترسی به حساب</h1><form onSubmit={submit}><label>ایمیل<input name="email" type="email" required autoComplete="email" /></label><button className="button primary">ارسال راهنما</button></form>{message && <p role="status">{message}</p>}</div></section>; }
