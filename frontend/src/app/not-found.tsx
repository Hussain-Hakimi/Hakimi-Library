import Link from "next/link";
import { cookies } from "next/headers";

export default async function NotFound() {
  const en = (await cookies()).get("hakimi-library-locale")?.value === "en";
  return <section className="not-found container"><p className="eyebrow">404</p><h1>{en ? "Page not found" : "این صفحه پیدا نشد"}</h1><p>{en ? "Check the address or continue exploring from the home page." : "نشانی را بررسی کنید یا از صفحهٔ اصلی به گشت‌وگذار ادامه دهید."}</p><Link className="button primary" href="/">{en ? "Return home" : "بازگشت به خانه"}</Link></section>;
}
