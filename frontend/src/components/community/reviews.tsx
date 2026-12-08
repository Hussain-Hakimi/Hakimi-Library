"use client";
import { FormEvent, useEffect, useState } from "react";
import { ApiError, api } from "@/lib/auth";
import { useLocale } from "@/i18n/locale-context";

type Review = { id: number; author: string; rating: number; body: string; created_at: string };
type ReviewsResponse = { results?: Review[]; average?: number | null };

export function Reviews({ slug }: { slug: string }) {
  const en = useLocale() === "en";
  const [items, setItems] = useState<Review[]>([]);
  const [average, setAverage] = useState<number | null>(null);
  const [message, setMessage] = useState("");
  useEffect(() => {
    let active = true;
    api<ReviewsResponse>(`/books/${slug}/reviews/`).then(data => {
      if (!active) return;
      setItems(data.results ?? []); setAverage(data.average ?? null);
    }).catch(() => { if (active) setMessage(en ? "Reviews are temporarily unavailable." : "نظرها فعلاً در دسترس نیستند."); });
    return () => { active = false; };
  }, [slug, en]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    try {
      const review = await api<Review>(`/books/${slug}/reviews/`, { method: "POST", body: JSON.stringify(Object.fromEntries(new FormData(event.currentTarget))) });
      setItems(current => [review, ...current]); event.currentTarget.reset();
      setMessage(en ? "Your review has been submitted for moderation." : "نظر شما برای بررسی ارسال شد.");
    } catch (reason) {
      if (reason instanceof ApiError && [401, 403].includes(reason.status)) setMessage(en ? "Sign in to submit a review." : "برای ثبت نظر وارد حساب خود شوید.");
      else setMessage(reason instanceof Error ? reason.message : (en ? "Could not submit review." : "ثبت نظر انجام نشد."));
    }
  }

  return <section className="reviews">
    <h2>{en ? "Reader reviews" : "دیدگاه خوانندگان"}</h2>
    <p>{average ? (en ? `Average rating: ${Number(average).toFixed(1)} / 5` : `میانگین امتیاز: ${Number(average).toFixed(1)} از ۵`) : (en ? "No ratings yet." : "هنوز امتیازی ثبت نشده است.")}</p>
    <form onSubmit={submit}>
      <select name="rating" defaultValue="5" aria-label={en ? "Rating" : "امتیاز"}>{[5,4,3,2,1].map(value => <option key={value} value={value}>{en ? `${value} stars` : `${value} ستاره`}</option>)}</select>
      <textarea name="body" required minLength={10} placeholder={en ? "Write your review" : "دیدگاه خود را بنویسید"} />
      <button className="button secondary">{en ? "Submit review" : "ارسال دیدگاه"}</button>
    </form>
    {message && <p role="status">{message}</p>}
    <div>{items.map(review => <article key={review.id}><strong>{review.author} · {review.rating}/{en ? "5" : "۵"}</strong><p>{review.body}</p></article>)}</div>
  </section>;
}
