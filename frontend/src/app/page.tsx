import BargDaneshHome from "@/components/home-page";
import { getBooks, getCategories } from "@/lib/catalog";
import { getArticles } from "@/lib/articles";

export default async function HomePage() {
  const [bookPage, categories, articlePage] = await Promise.all([
    getBooks("ordering=-created_at&page_size=6"),
    getCategories(),
    getArticles("ordering=-published_at&page_size=6"),
  ]);

  return (
    <BargDaneshHome
      books={bookPage?.results ?? []}
      bookCount={bookPage?.count ?? 0}
      categories={categories ?? []}
      articles={articlePage?.results ?? []}
      articleCount={articlePage?.count ?? 0}
    />
  );
}
