"use client";
import { AuthForm } from "@/components/auth-form";
import Link from "next/link";
import { useLocale } from "@/i18n/locale-context";
export default function LoginPage() {
  const en = useLocale() === "en";
  return <><AuthForm mode="login" /><p className="reset-link"><Link href="/password-reset">{en ? "Forgot your password?" : "گذرواژه‌تان را فراموش کرده‌اید؟"}</Link></p></>;
}
