"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";
import { api, notifyAuthStateChanged } from "@/lib/auth";
import { useLocale } from "@/i18n/locale-context";
import { GoogleSignInButton } from "@/components/google-sign-in-button";

function getReturnPath(): string {
  const requested = new URLSearchParams(window.location.search).get("next");
  // Only allow local paths. Reject protocol-relative URLs to prevent open redirects.
  return requested && requested.startsWith("/") && !requested.startsWith("//")
    ? requested
    : "/account";
}

export function AuthForm({ mode }: Readonly<{ mode: "login" | "register" }>) {
  const router = useRouter();
  const en = useLocale() === "en";
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);
  const register = mode === "register";

  async function finishAuthentication(endpoint: string, payload: Record<string, unknown>) {
    setError("");
    setPending(true);
    try {
      await api(endpoint, { method: "POST", body: JSON.stringify(payload) });
      notifyAuthStateChanged();
      router.replace(getReturnPath());
      router.refresh();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : (en ? "Something went wrong." : "خطایی رخ داد."));
    } finally {
      setPending(false);
    }
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = Object.fromEntries(new FormData(event.currentTarget));
    await finishAuthentication("/auth/" + (register ? "register/" : "login/"), data);
  }

  async function signInWithGoogle(credential: string) {
    await finishAuthentication("/auth/google/", { credential });
  }

  return (
    <section className="auth-page container">
      <div className="auth-card">
        <p className="eyebrow">{register ? (en ? "Create account" : "ایجاد حساب") : (en ? "Welcome back" : "خوش آمدید")}</p>
        <h1>{register ? (en ? "Join the library" : "به کتابخانه بپیوندید") : (en ? "Sign in to your account" : "وارد حساب خود شوید")}</h1>

        <GoogleSignInButton onCredential={signInWithGoogle} text={register ? "signup_with" : "continue_with"} />
        {process.env.NEXT_PUBLIC_GOOGLE_CLIENT_ID && (
          <div className="auth-divider"><span>{en ? "or use your account" : "یا با حساب خود وارد شوید"}</span></div>
        )}

        <form onSubmit={submit}>
          {register && (
            <>
              <label>{en ? "Username" : "نام کاربری"}<input name="username" required autoComplete="username" /></label>
              <label>{en ? "Email" : "ایمیل"}<input name="email" type="email" required autoComplete="email" /></label>
              <label>{en ? "First name" : "نام"}<input name="first_name" autoComplete="given-name" /></label>
            </>
          )}
          {!register && <label>{en ? "Username" : "نام کاربری"}<input name="username" required autoComplete="username" /></label>}
          <label>{en ? "Password" : "گذرواژه"}<input name="password" type="password" minLength={12} required autoComplete={register ? "new-password" : "current-password"} /></label>
          {error && <p className="form-error" role="alert">{error}</p>}
          <button className="button primary" disabled={pending}>
            {pending ? (en ? "Please wait…" : "لطفاً صبر کنید…") : register ? (en ? "Create account" : "ساخت حساب") : (en ? "Sign in" : "ورود")}
          </button>
        </form>
        <p>{register ? (en ? "Already have an account?" : "حساب دارید؟") : (en ? "New to the library?" : "حساب ندارید؟")} <Link href={register ? "/login" : "/register"}>{register ? (en ? "Sign in" : "وارد شوید") : (en ? "Join now" : "عضو شوید")}</Link></p>
      </div>
    </section>
  );
}
