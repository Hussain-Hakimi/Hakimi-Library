import { cookies } from "next/headers";
import { PdfReader } from "@/components/reader/pdf-reader";

export default async function ReaderPage({ params }: Readonly<{ params: Promise<{ slug: string }> }>) {
  const en = (await cookies()).get("hakimi-library-locale")?.value === "en";
  return <section className="reader-page container"><p className="eyebrow">{en ? "Reading room" : "محیط مطالعه"}</p><PdfReader slug={(await params).slug} /></section>;
}
