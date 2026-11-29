"use client";

import { FormEvent, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api, currentUser, type User } from "@/lib/auth";

export default function AccountPage() {
  const router = useRouter(); const [user, setUser] = useState<User | null>(null); const [error, setError] = useState("");
  useEffect(() => { currentUser().then(setUser).catch(() => router.replace("/login")); }, [router]);
  async function signOut() { try { await api("/auth/logout/", { method: "POST" }); router.replace("/"); router.refresh(); } catch { setError("خروج از حساب انجام نشد."); } }
  async function updateProfile(event: FormEvent<HTMLFormElement>) { event.preventDefault(); try { const updated = await api<User>("/auth/profile/", { method: "PATCH", body: JSON.stringify(Object.fromEntries(new FormData(event.currentTarget))) }); setUser(updated); setError(""); } catch (reason) { setError(reason instanceof Error ? reason.message : "ذخیره انجام نشد."); } }
  async function updatePassword(event: FormEvent<HTMLFormElement>) { event.preventDefault(); try { await api("/auth/password/change/", { method: "POST", body: JSON.stringify(Object.fromEntries(new FormData(event.currentTarget))) }); event.currentTarget.reset(); setError("گذرواژه با موفقیت تغییر کرد."); } catch (reason) { setError(reason instanceof Error ? reason.message : "تغییر گذرواژه انجام نشد."); } }
  if (!user) return <section className="account-page container"><p>در حال بررسی حساب…</p></section>;
  return <section className="account-page container"><p className="eyebrow">حساب من</p><h1>خوش آمدید، {user.first_name || user.username}</h1><div className="account-panel"><div><span>نام کاربری</span><strong>{user.username}</strong></div><div><span>ایمیل</span><strong>{user.email || "—"}</strong></div><div><span>نوع حساب</span><strong>{user.role}</strong></div></div>{error && <p className="form-error" role="alert">{error}</p>}<div className="settings-grid"><form onSubmit={updateProfile}><h2>اطلاعات حساب</h2><label>نام<input name="first_name" defaultValue={user.first_name} /></label><label>نام خانوادگی<input name="last_name" defaultValue={user.last_name} /></label><label>ایمیل<input name="email" type="email" defaultValue={user.email} /></label><button className="button primary">ذخیرهٔ تغییرات</button></form><form onSubmit={updatePassword}><h2>تغییر گذرواژه</h2><label>گذرواژهٔ فعلی<input name="current_password" type="password" minLength={12} required /></label><label>گذرواژهٔ جدید<input name="new_password" type="password" minLength={12} required /></label><button className="button primary">تغییر گذرواژه</button></form></div><button className="button secondary" onClick={signOut}>خروج از حساب</button></section>;
}
