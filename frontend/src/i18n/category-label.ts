import type { Locale } from "./content";

type BilingualCategory = {
  name_en?: string | null;
  name_fa?: string | null;
};

/**
 * Category labels are interface-facing taxonomy, so never fall back to the
 * canonical name when it may be written in the other language. Missing
 * translations are explicit until an administrator fills them in.
 */
export function categoryLabel(category: BilingualCategory, locale: Locale): string {
  if (locale === "en") return category.name_en?.trim() || "Translation needed";
  return category.name_fa?.trim() || "نیازمند ترجمه";
}

type BilingualCategoryDescription = {
  description_en?: string | null;
  description_fa?: string | null;
};

export function categoryDescription(category: BilingualCategoryDescription, locale: Locale): string {
  if (locale === "en") return category.description_en?.trim() || "Description translation needed";
  return category.description_fa?.trim() || "توضیحات نیازمند ترجمه";
}

type BilingualCategoryDescription = {
  description_en?: string | null;
  description_fa?: string | null;
};

export function categoryDescription(category: BilingualCategoryDescription, locale: Locale): string {
  if (locale === "en") return category.description_en?.trim() || "Description translation needed";
  return category.description_fa?.trim() || "توضیحات نیازمند ترجمه";
}
