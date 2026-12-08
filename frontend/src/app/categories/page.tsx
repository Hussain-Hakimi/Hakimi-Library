import { getCategories } from "@/lib/catalog";
import { CategoriesPage } from "@/components/catalog/categories-page";

export default async function CategoriesRoute() {
  const categories = await getCategories();
  return <CategoriesPage categories={categories ?? []} />;
}
