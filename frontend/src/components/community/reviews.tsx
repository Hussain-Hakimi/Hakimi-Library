"use client";

import { FormEvent, useEffect, useState } from "react";
import { ApiError, api } from "@/lib/auth";

type Review = {
  id: number;
  author: string;
  rating: number;
  body: string;
  created_at: string;
};

type ReviewsResponse = {
  results?: Review[];
  average?: number | null;
};

export function Reviews({ slug }: { slug: string }) {
  const [items, setItems] = useState<Review[]>([]);
  const [average, setAverage] = useState<number | null>(null);
  const [message, setMessage] = useState("");

  useEffect(() => {
    let active = true;

    api<ReviewsResponse>(`/books/${slug}/reviews/`)
      .then((data) => {
        if (!active) return;
        setItems(data.results ?? []);
        setAverage(data.average ?? null);
      })
      .catch(() => {
        if (active) setMessage("نظرها فعلاً در دسترس نیستند.");
      });

    return () => {
      active = false;
    };
  }, [slug]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    try {
      const review = await api<Review>(`/books/${slug}/reviews/`, {
        method: "POST",
        body: JSON.stringify(
          Object.fromEntries(new FormData(event.currentTarget)),
        ),
      });
      setItems((current) => [review, ...current]);
      event.currentTarget.reset();
      setMessage("نظر شما برای بررسی ارسال شد.");
    } catch (reason) {
      if (reason instanceof ApiError && [401, 403].includes(reason.status)) {
        setMessage("برای ثبت نظر وارد حساب خود شوید.");
      } else {
        setMessage(
          reason instanceof Error ? reason.message : "ثبت نظر انجام نشد.",
        );
      }
    }
  }

  return (
    <section className="reviews">
      <h2>دیدگاه خوانندگان</h2>
      <p>
        {average
          ? `میانگین امتیاز: ${Number(average).toFixed(1)} از ۵`
          : "هنوز امتیازی ثبت نشده است."}
      </p>
      <form onSubmit={submit}>
        <select name="rating" defaultValue="5" aria-label="امتیاز">
          <option value="5">۵ ستاره</option>
          <option value="4">۴ ستاره</option>
          <option value="3">۳ ستاره</option>
          <option value="2">۲ ستاره</option>
          <option value="1">۱ ستاره</option>
        </select>
        <textarea
          name="body"
          required
          minLength={10}
          placeholder="دیدگاه خود را بنویسید"
        />
        <button className="button secondary">ارسال دیدگاه</button>
      </form>
      {message && <p>{message}</p>}
      <div>
        {items.map((review) => (
          <article key={review.id}>
            <strong>
              {review.author} · {review.rating}/۵
            </strong>
            <p>{review.body}</p>
          </article>
        ))}
      </div>
    </section>
  );
}
