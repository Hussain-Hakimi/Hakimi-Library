"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { api } from "@/lib/auth";

export function FavoriteButton({ slug }: Readonly<{ slug: string }>) { const router = useRouter(); const [saved, setSaved] = useState(false); const [message, setMessage] = useState(""); async function save() { try { await api("/library/favorites/", { method: "POST", body: JSON.stringify({ slug }) }); setSaved(true); } catch { setMessage("برای افزودن به کتابخانه، وارد حساب خود شوید."); } } return <div className="favorite-action"><button type="button" onClick={save} className="button secondary" disabled={saved}>{saved ? "ذخیره شد" : "افزودن به کتابخانه"}</button>{message && <button className="login-prompt" onClick={() => router.push("/login")}>{message}</button>}</div>; }
