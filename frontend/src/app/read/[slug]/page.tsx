import { PdfReader } from "@/components/reader/pdf-reader";

export default async function ReaderPage({ params }: Readonly<{ params: Promise<{ slug: string }> }>) { return <section className="reader-page container"><p className="eyebrow">محیط مطالعه</p><PdfReader slug={(await params).slug} /></section>; }
