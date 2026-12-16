export type ArticleTag = { name: string; slug: string };
export type ArticleCategory = {
  id?: number;
  name: string;
  name_en?: string;
  name_fa?: string;
  slug: string;
  description: string;
  description_en?: string;
  description_fa?: string;
  article_count?: number;
};
export type Article = {
  id: number;
  title: string;
  slug: string;
  excerpt: string;
  cover_image_url: string;
  author: string;
  category: ArticleCategory;
  categories?: ArticleCategory[];
  tags: ArticleTag[];
  language: "fa" | "en";
  status: "draft" | "published" | "archived";
  featured: boolean;
  published_at: string | null;
  updated_at: string;
  content?: Record<string, unknown>;
  seo_title?: string;
  seo_description?: string;
  created_at?: string;
};
export type PaginatedArticles = {
  count: number;
  next: string | null;
  previous: string | null;
  results: Article[];
};

const backendOrigin =
  process.env.BACKEND_ORIGIN ||
  (process.env.NODE_ENV === "production" ? "" : "http://localhost:8000");

if (!backendOrigin) {
  throw new Error("BACKEND_ORIGIN is required for production article requests.");
}

const apiBase = `${new URL(backendOrigin).origin}/api`;

async function request<T>(path: string): Promise<T | null> {
  try {
    const response = await fetch(`${apiBase}${path}`, {
      next: { revalidate: 60 },
    });
    if (!response.ok) return null;
    return await response.json() as T;
  } catch {
    return null;
  }
}

export const getArticles = (searchParams = "") =>
  request<PaginatedArticles>(
    `/articles/${searchParams ? `?${searchParams}` : ""}`,
  );
export const getArticle = (slug: string) =>
  request<Article>(`/articles/${slug}/`);
export const getArticleCategories = () =>
  request<ArticleCategory[]>("/article-categories/");
