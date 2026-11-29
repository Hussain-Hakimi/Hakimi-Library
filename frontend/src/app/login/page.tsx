import { AuthForm } from "@/components/auth-form";
import Link from "next/link";
export default function LoginPage() { return <><AuthForm mode="login" /><p className="reset-link"><Link href="/password-reset">گذرواژه‌تان را فراموش کرده‌اید؟</Link></p></>; }
