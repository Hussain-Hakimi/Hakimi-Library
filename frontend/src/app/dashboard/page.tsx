"use client";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/auth";
import { useLocale } from "@/i18n/locale-context";
type Data = { favorites: number; books_opened: number; reviews: number; recent_reviews: { id: number; body: string; rating: number }[] };
export default function Dashboard() {
  const en = useLocale() === "en";
  const router = useRouter();
  const [data, setData] = useState<Data | null>(null);
  useEffect(() => { api<Data>("/dashboard/").then(setData).catch(() => router.replace("/login")); }, [router]);
  if (!data) return <section className="library-page container">{en ? "Loading…" : "در حال بارگذاری…"}</section>;
  return <section className="library-page container"><p className="eyebrow">{en ? "My dashboard" : "داشبورد من"}</p><h1>{en ? "Your activity summary" : "خلاصهٔ فعالیت شما"}</h1><div className="account-panel"><div><span>{en ? "Favorites" : "علاقه‌مندی‌ها"}</span><strong>{data.favorites}</strong></div><div><span>{en ? "Books opened" : "کتاب‌های بازشده"}</span><strong>{data.books_opened}</strong></div><div><span>{en ? "Reviews" : "دیدگاه‌ها"}</span><strong>{data.reviews}</strong></div></div><div className="library-section"><h2>{en ? "Recent reviews" : "دیدگاه‌های اخیر"}</h2>{data.recent_reviews.map(review => <article key={review.id}><strong>{review.rating}/5</strong><p>{review.body}</p></article>)}</div></section>;
}
