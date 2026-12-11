export type Author = { name: string; name_en?: string; name_fa?: string; slug: string };
export type Category = { id?: number; name: string; name_en?: string; name_fa?: string; slug: string; description: string; description_en?: string; description_fa?: string; book_count?: number };
export type Book = { title: string; title_en?: string; title_fa?: string; slug: string; authors: Author[]; categories: Category[]; language: "fa" | "en" | "ar" | "multi" | "other"; cover_image_url: string; publication_year: number | null; is_readable: boolean; is_downloadable: boolean; description?: string; short_description?: string; publisher?: string; file_format?: string; file_size_bytes?: number | null; license_name?: string; original_title?: string; original_language?: string; edition?: string; isbn10?: string; isbn13?: string; page_count?: number | null; keywords?: string[] };
export type PaginatedBooks = { count: number; next: string | null; previous: string | null; results: Book[] };

// This module is used by Server Components; browser requests use the same-origin API proxy.
const backendOrigin =
  process.env.BACKEND_ORIGIN ||
  (process.env.NODE_ENV === "production" ? "" : "http://localhost:8000");

if (!backendOrigin) {
  throw new Error("BACKEND_ORIGIN is required for production catalog requests.");
}

const apiBase = `${new URL(backendOrigin).origin}/api`;

async function request<T>(path: string): Promise<T | null> {
  try {
    const response = await fetch(`${apiBase}${path}`, { next: { revalidate: 60 } });
    if (!response.ok) {
      console.error("Catalog API request failed.", { status: response.status });
      return null;
    }
    return await response.json() as T;
  } catch (error) {
    console.error("Catalog API request could not be completed.", error);
    return null;
  }
}

export const getBooks = (searchParams = "") => request<PaginatedBooks>(`/books/${searchParams ? `?${searchParams}` : ""}`);
export const getBook = (slug: string) => request<Book>(`/books/${slug}/`);
export const getCategories = () => request<Category[]>("/categories/");
