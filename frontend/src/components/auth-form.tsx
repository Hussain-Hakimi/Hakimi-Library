"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";
import { api } from "@/lib/auth";
import { useLocale } from "@/i18n/locale-context";

export function AuthForm({ mode }: Readonly<{ mode: "login" | "register" }>) {
  const router = useRouter();
  const en = useLocale() === "en";
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);
  const register = mode === "register";
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setError(""); setPending(true);
    const data = Object.fromEntries(new FormData(event.currentTarget));
    try { await api(`/auth/${register ? "register" : "login"}/`, { method: "POST", body: JSON.stringify(data) }); router.replace("/account"); router.refresh(); }
    catch (reason) { setError(reason instanceof Error ? reason.message : (en ? "Something went wrong." : "خطایی رخ داد.")); }
    finally { setPending(false); }
  }
  return <section className="auth-page container"><div className="auth-card">
    <p className="eyebrow">{register ? (en ? "Create account" : "ایجاد حساب") : (en ? "Welcome back" : "خوش آمدید")}</p>
    <h1>{register ? (en ? "Join the library" : "به کتابخانه بپیوندید") : (en ? "Sign in to your account" : "وارد حساب خود شوید")}</h1>
    <form onSubmit={submit}>
      {register && <><label>{en ? "Username" : "نام کاربری"}<input name="username" required autoComplete="username" /></label><label>{en ? "Email" : "ایمیل"}<input name="email" type="email" required autoComplete="email" /></label><label>{en ? "First name" : "نام"}<input name="first_name" autoComplete="given-name" /></label></>}
      {!register && <label>{en ? "Username" : "نام کاربری"}<input name="username" required autoComplete="username" /></label>}
      <label>{en ? "Password" : "گذرواژه"}<input name="password" type="password" minLength={12} required autoComplete={register ? "new-password" : "current-password"} /></label>
      {error && <p className="form-error" role="alert">{error}</p>}
      <button className="button primary" disabled={pending}>{pending ? (en ? "Please wait…" : "لطفاً صبر کنید…") : register ? (en ? "Create account" : "ساخت حساب") : (en ? "Sign in" : "ورود")}</button>
    </form>
    <p>{register ? (en ? "Already have an account?" : "حساب دارید؟") : (en ? "New to the library?" : "حساب ندارید؟")} <Link href={register ? "/login" : "/register"}>{register ? (en ? "Sign in" : "وارد شوید") : (en ? "Join now" : "عضو شوید")}</Link></p>
  </div></section>;
}
