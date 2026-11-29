"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/auth";
import type { Book } from "@/lib/catalog";

type Favorite = { id: number; book: Book }; type History = { book: Book; last_opened_at: string; progress: { current_page: number; percent_complete: string } | null };
export default function LibraryPage() { const router = useRouter(); const [favorites, setFavorites] = useState<Favorite[]>([]); const [history, setHistory] = useState<History[]>([]); const [ready, setReady] = useState(false); useEffect(() => { Promise.all([api<Favorite[]>("/library/favorites/"), api<History[]>("/library/history/")]).then(([fav, recent]) => { setFavorites(fav); setHistory(recent); setReady(true); }).catch(() => router.replace("/login")); }, [router]); if (!ready) return <section className="library-page container"><p>در حال بارگذاری کتابخانهٔ شما…</p></section>; return <section className="library-page container"><p className="eyebrow">کتابخانهٔ من</p><h1>مسیر مطالعهٔ شما</h1><div className="library-section"><h2>علاقه‌مندی‌ها</h2>{favorites.length ? <div className="library-list">{favorites.map(({ id, book }) => <Link href={`/books/${book.slug}`} key={id}><strong>{book.title}</strong><span>{book.authors.map(author => author.name).join("، ")}</span></Link>)}</div> : <p>هنوز کتابی را به علاقه‌مندی‌ها اضافه نکرده‌اید.</p>}</div><div className="library-section"><h2>اخیراً خوانده‌شده</h2>{history.length ? <div className="library-list">{history.map(({ book, progress, last_opened_at }) => <Link href={`/read/${book.slug}`} key={book.slug}><strong>{book.title}</strong><span>{progress ? `صفحهٔ ${progress.current_page} · ${progress.percent_complete}%` : "شروع مطالعه"} · {new Date(last_opened_at).toLocaleDateString("fa-IR")}</span></Link>)}</div> : <p>با باز کردن یک کتاب قابل مطالعه، تاریخچهٔ شما اینجا ظاهر می‌شود.</p>}</div></section>; }
