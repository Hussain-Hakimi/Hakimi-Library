import type { MetadataRoute } from "next";
import { getArticles } from "@/lib/articles";

export const revalidate = 60;

export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const baseUrl = process.env.NEXT_PUBLIC_SITE_URL ?? "http://localhost:3000";
  const staticEntries = ["", "/books", "/categories", "/articles", "/about", "/contact", "/privacy", "/terms"].map(path => ({ url: `${baseUrl}${path}`, lastModified: new Date(), changeFrequency: "weekly" as const, priority: path === "" ? 1 : 0.7 }));
  const firstPage = await getArticles("page_size=48&page=1");
  const pages = firstPage
    ? await Promise.all(
        Array.from(
          { length: Math.ceil(firstPage.count / 48) - 1 },
          (_, index) => getArticles(`page_size=48&page=${index + 2}`),
        ),
      )
    : [];
  const articles = [...(firstPage?.results ?? []), ...pages.flatMap((page) => page?.results ?? [])];
  const articleEntries = articles.map((article) => ({
    url: `${baseUrl}/articles/${article.slug}`,
    lastModified: article.updated_at ? new Date(article.updated_at) : new Date(),
    changeFrequency: "weekly" as const,
    priority: 0.8,
  }));
  return [...staticEntries, ...articleEntries];
}
