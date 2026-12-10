"use client";

import { FormEvent, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { api, currentUser, notifyAuthStateChanged, type User } from "@/lib/auth";
import { useLocale } from "@/i18n/locale-context";
import { GoogleSignInButton } from "@/components/google-sign-in-button";

export default function AccountPage() {
  const en = useLocale() === "en";
  const router = useRouter();
  const [user, setUser] = useState<User | null>(null);
  const [message, setMessage] = useState("");

  useEffect(() => {
    currentUser()
      .then(setUser)
      .catch(() => router.replace("/login?next=%2Faccount"));
  }, [router]);

  async function signOut() {
    try {
      await api("/auth/logout/", { method: "POST" });
      notifyAuthStateChanged();
      router.replace("/");
      router.refresh();
    } catch {
      setMessage(en ? "Could not sign out." : "خروج از حساب انجام نشد.");
    }
  }

  async function updateProfile(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    try {
      const updated = await api<User>("/auth/profile/", {
        method: "PATCH",
        body: JSON.stringify(Object.fromEntries(new FormData(event.currentTarget))),
      });
      setUser(updated);
      notifyAuthStateChanged();
      setMessage(en ? "Profile saved." : "اطلاعات حساب ذخیره شد.");
    } catch (reason) {
      setMessage(reason instanceof Error ? reason.message : (en ? "Could not save changes." : "ذخیره انجام نشد."));
    }
  }

  async function updatePassword(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    try {
      await api("/auth/password/change/", {
        method: "POST",
        body: JSON.stringify(Object.fromEntries(new FormData(event.currentTarget))),
      });
      event.currentTarget.reset();
      setMessage(en ? "Password changed successfully." : "گذرواژه با موفقیت تغییر کرد.");
    } catch (reason) {
      setMessage(reason instanceof Error ? reason.message : (en ? "Could not change password." : "تغییر گذرواژه انجام نشد."));
    }
  }

  async function connectGoogle(credential: string) {
    setMessage("");
    try {
      const updated = await api<User>("/auth/google/link/", {
        method: "POST",
        body: JSON.stringify({ credential }),
      });
      setUser(updated);
      notifyAuthStateChanged();
      setMessage(en ? "Google account connected successfully." : "حساب گوگل با موفقیت متصل شد.");
    } catch (reason) {
      setMessage(reason instanceof Error ? reason.message : (en ? "Could not connect Google." : "اتصال گوگل انجام نشد."));
    }
  }

  if (!user) {
    return <section className="account-page container"><p>{en ? "Checking account…" : "در حال بررسی حساب…"}</p></section>;
  }

  const roleNames: Record<string, string> = {
    super_admin: en ? "Super administrator" : "مدیر ارشد",
    admin: en ? "Administrator" : "مدیر",
    editor: en ? "Editor" : "ویراستار",
    moderator: en ? "Moderator" : "ناظر",
    member: en ? "Member" : "عضو",
  };

  return (
    <section className="account-page container">
      <p className="eyebrow">{en ? "My account" : "حساب من"}</p>
      <h1>{en ? "Welcome" : "خوش آمدید"}، {user.first_name || user.username}</h1>
      <div className="account-panel">
        <div><span>{en ? "Username" : "نام کاربری"}</span><strong>{user.username}</strong></div>
        <div><span>{en ? "Email" : "ایمیل"}</span><strong>{user.email || "—"}</strong></div>
        <div><span>{en ? "Account type" : "نوع حساب"}</span><strong>{roleNames[user.role] ?? user.role}</strong></div>
      </div>

      <div className="account-quick-links">
        <Link className="button secondary" href="/library">{en ? "Open my library" : "رفتن به کتابخانهٔ من"}</Link>
        {["super_admin", "admin", "editor"].includes(user.role) && (
          <Link className="button secondary" href="/admin">{en ? "Open admin dashboard" : "ورود به داشبورد مدیریت"}</Link>
        )}
      </div>

      <section className="account-provider-panel">
        <div>
          <h2>{en ? "Google sign-in" : "ورود با گوگل"}</h2>
          <p>{user.google_linked
            ? (en ? "Your Google account is connected." : "حساب گوگل شما متصل است.")
            : (en ? "Connect Google to sign in without entering your password." : "حساب گوگل را متصل کنید تا بدون وارد کردن گذرواژه وارد شوید.")}</p>
        </div>
        {user.google_linked
          ? <span className="account-connected">{en ? "Connected" : "متصل است"}</span>
          : user.email
            ? <GoogleSignInButton onCredential={connectGoogle} text="continue_with" />
            : <p className="form-message">{en ? "Add and verify an email address before connecting Google." : "پیش از اتصال گوگل، نشانی ایمیل را اضافه و تأیید کنید."}</p>}
      </section>

      {message && <p className="form-message" role="status">{message}</p>}

      <div className="settings-grid">
        <form onSubmit={updateProfile}>
          <h2>{en ? "Profile information" : "اطلاعات حساب"}</h2>
          <label>{en ? "First name" : "نام"}<input name="first_name" defaultValue={user.first_name} /></label>
          <label>{en ? "Last name" : "نام خانوادگی"}<input name="last_name" defaultValue={user.last_name} /></label>
          <label>{en ? "Email" : "ایمیل"}<input name="email" type="email" defaultValue={user.email} /></label>
          <button className="button primary">{en ? "Save changes" : "ذخیرهٔ تغییرات"}</button>
        </form>

        {user.has_password ? (
          <form onSubmit={updatePassword}>
            <h2>{en ? "Change password" : "تغییر گذرواژه"}</h2>
            <label>{en ? "Current password" : "گذرواژهٔ فعلی"}<input name="current_password" type="password" minLength={12} required /></label>
            <label>{en ? "New password" : "گذرواژهٔ جدید"}<input name="new_password" type="password" minLength={12} required /></label>
            <button className="button primary">{en ? "Change password" : "تغییر گذرواژه"}</button>
          </form>
        ) : (
          <div className="account-password-note">
            <h2>{en ? "Password" : "گذرواژه"}</h2>
            <p>{en ? "This account uses Google sign-in and does not have a BargDanesh password." : "این حساب با گوگل وارد می‌شود و گذرواژهٔ جداگانه‌ای در برگ دانش ندارد."}</p>
          </div>
        )}
      </div>

      <button className="button secondary" onClick={signOut}>{en ? "Sign out" : "خروج از حساب"}</button>
    </section>
  );
}
