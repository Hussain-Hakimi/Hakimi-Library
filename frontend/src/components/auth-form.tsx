"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";
import { api } from "@/lib/auth";

export function AuthForm({ mode }: Readonly<{ mode: "login" | "register" }>) {
  const router = useRouter(); const [error, setError] = useState(""); const [pending, setPending] = useState(false);
  const register = mode === "register";
  async function submit(event: FormEvent<HTMLFormElement>) { event.preventDefault(); setError(""); setPending(true); const data = Object.fromEntries(new FormData(event.currentTarget)); try { await api(`/auth/${register ? "register" : "login"}/`, { method: "POST", body: JSON.stringify(data) }); router.replace("/account"); router.refresh(); } catch (reason) { setError(reason instanceof Error ? reason.message : "خطایی رخ داد."); } finally { setPending(false); } }
  return <section className="auth-page container"><div className="auth-card"><p className="eyebrow">{register ? "ایجاد حساب" : "خوش آمدید"}</p><h1>{register ? "به کتابخانه بپیوندید" : "وارد حساب خود شوید"}</h1><form onSubmit={submit}>{register && <><label>نام کاربری<input name="username" required autoComplete="username" /></label><label>ایمیل<input name="email" type="email" required autoComplete="email" /></label><label>نام<input name="first_name" autoComplete="given-name" /></label></>} {!register && <label>نام کاربری<input name="username" required autoComplete="username" /></label>}<label>گذرواژه<input name="password" type="password" minLength={12} required autoComplete={register ? "new-password" : "current-password"} /></label>{error && <p className="form-error" role="alert">{error}</p>}<button className="button primary" disabled={pending}>{pending ? "لطفاً صبر کنید…" : register ? "ساخت حساب" : "ورود"}</button></form><p>{register ? "حساب دارید؟" : "حساب ندارید؟"} <Link href={register ? "/login" : "/register"}>{register ? "وارد شوید" : "عضو شوید"}</Link></p></div></section>;
}
