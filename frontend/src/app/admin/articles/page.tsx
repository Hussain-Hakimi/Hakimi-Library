"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import type { FormEvent } from "react";
import type { JSONContent } from "@tiptap/core";
import { ArticleContent } from "@/components/articles/article-content";
import { RichTextEditor } from "@/components/articles/rich-text-editor";
import { api, currentUser } from "@/lib/auth";
import type { User } from "@/lib/auth";
import { useLocale } from "@/i18n/locale-context";
import { categoryLabel } from "@/i18n/category-label";
import type { Article, ArticleCategory, PaginatedArticles } from "@/lib/articles";

type ArticleDraft = Article & { cover_media_id?: string | null };
type UploadTicket = {
  public_id: string;
  upload_url: string;
  expires_in: number;
};
type VerifiedMedia = { public_id: string; url: string; purpose: string };

const EMPTY_CONTENT: JSONContent = {
  type: "doc",
  content: [{ type: "paragraph" }],
};

export default function ArticleManagementPage() {
  const router = useRouter();
  const en = useLocale() === "en";
  const t = (fa: string, english: string) => en ? english : fa;
  const [user, setUser] = useState<User | null>(null);
  const [articles, setArticles] = useState<Article[]>([]);
  const [categories, setCategories] = useState<ArticleCategory[]>([]);
  const [editingCategory, setEditingCategory] = useState<ArticleCategory | null>(null);
  const [article, setArticle] = useState<ArticleDraft | null>(null);
  const [content, setContent] = useState<JSONContent>(EMPTY_CONTENT);
  const [tagNames, setTagNames] = useState("");
  const [preview, setPreview] = useState(false);
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);

  const loadArticles = useCallback(async () => {
    const data = await api<PaginatedArticles>("/admin/articles/");
    setArticles(data.results);
  }, []);

  useEffect(() => {
    currentUser()
      .then(async (current) => {
        if (!["super_admin", "admin", "editor"].includes(current.role)) {
          throw new Error("Not permitted");
        }
        setUser(current);
        const [categoryList] = await Promise.all([
          api<ArticleCategory[]>("/admin/article-categories/"),
          loadArticles(),
        ]);
        setCategories(categoryList);
      })
      .catch(() => router.replace("/account"));
  }, [loadArticles, router]);

  function startNewArticle() {
    setArticle({
      id: 0,
      title: "",
      slug: "",
      excerpt: "",
      cover_image_url: "",
      cover_media_id: null,
      author: "",
      category: categories[0] ?? { name: "", slug: "", description: "" },
      categories: categories[0] ? [categories[0]] : [],
      tags: [],
      language: "fa",
      status: "draft",
      featured: false,
      published_at: null,
      updated_at: "",
      content: EMPTY_CONTENT as Record<string, unknown>,
      seo_title: "",
      seo_description: "",
    });
    setContent(EMPTY_CONTENT);
    setTagNames("");
    setPreview(false);
    setMessage("");
  }

  async function editArticle(summary: Article) {
    setBusy(true);
    try {
      const detail = await api<ArticleDraft>(`/admin/articles/${summary.id}/`);
      setArticle(detail);
      setContent((detail.content as JSONContent | undefined) ?? EMPTY_CONTENT);
      setTagNames(detail.tags.map((tag) => tag.name).join(", "));
      setPreview(false);
      setMessage("");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : t("بارگذاری مقاله انجام نشد.", "Could not load article."));
    } finally {
      setBusy(false);
    }
  }

  async function saveDraft(event?: FormEvent<HTMLFormElement>) {
    event?.preventDefault();
    if (!article) return null;
    if (!article.title.trim() || !article.category?.slug) {
      setMessage(t("پیش از ذخیره، عنوان و دسته‌بندی را انتخاب کنید.", "Enter a title and select a category before saving."));
      return null;
    }
    setBusy(true);
    setMessage("");
    const payload = {
      title: article.title,
      slug: article.slug,
      excerpt: article.excerpt,
      content,
      category: categories.find((item) => item.slug === article.category.slug)?.id,
      category_ids: (article.categories?.length ? article.categories : [article.category]).map((item) => categories.find((candidate) => candidate.slug === item.slug)?.id).filter((id): id is number => typeof id === "number"),
      language: article.language,
      featured: article.featured,
      seo_title: article.seo_title || "",
      seo_description: article.seo_description || "",
      tags: tagNames.split(",").map((tag) => tag.trim()).filter(Boolean),
      cover_media_id: article.cover_media_id ?? "",
    };
    try {
      const saved = article.id
        ? await api<ArticleDraft>(`/admin/articles/${article.id}/`, {
            method: "PATCH",
            body: JSON.stringify(payload),
          })
        : await api<ArticleDraft>("/admin/articles/", {
            method: "POST",
            body: JSON.stringify(payload),
          });
      setArticle(saved);
      await loadArticles();
      setMessage(t("پیش‌نویس ذخیره شد.", "Draft saved."));
      return saved;
    } catch (error) {
      setMessage(error instanceof Error ? error.message : t("ذخیرهٔ پیش‌نویس انجام نشد.", "Could not save draft."));
      return null;
    } finally {
      setBusy(false);
    }
  }

  async function uploadMedia(file: File, purpose: "cover" | "inline") {
    if (!article) throw new Error(t("پیش از افزودن تصویر، پیش‌نویس را ایجاد یا ذخیره کنید.", "Create or save the draft before adding images."));
    if (!["image/jpeg", "image/png", "image/webp"].includes(file.type)) {
      throw new Error(t("یک تصویر JPEG، PNG یا WebP انتخاب کنید.", "Choose a JPEG, PNG, or WebP image."));
    }
    if (file.size < 1 || file.size > 10 * 1024 * 1024) {
      throw new Error(t("حجم تصویر باید حداکثر ۱۰ مگابایت باشد.", "Images must be 10 MB or smaller."));
    }
    const saved = article.id ? article : await saveDraft();
    if (!saved?.id) throw new Error(t("پیش از بارگذاری تصویر، پیش‌نویس مقاله را ذخیره کنید.", "Save the article draft before uploading images."));
    const ticket = await api<UploadTicket>("/admin/articles/media/upload/", {
      method: "POST",
      body: JSON.stringify({
        article_id: saved.id,
        filename: file.name,
        size_bytes: file.size,
        content_type: file.type,
        purpose,
      }),
    });
    const uploaded = await fetch(ticket.upload_url, {
      method: "PUT",
      headers: { "Content-Type": file.type },
      body: file,
    });
    if (!uploaded.ok) throw new Error(t("بارگذاری تصویر در فضای خصوصی انجام نشد.", "The image could not be uploaded to private storage."));
    const verified = await api<VerifiedMedia>(
      `/admin/articles/media/${ticket.public_id}/verify/`,
      { method: "POST" },
    );
    return verified;
  }

  async function uploadInlineImage(file: File) {
    try {
      const media = await uploadMedia(file, "inline");
      setMessage(t("تصویر بارگذاری و تأیید شد.", "Image uploaded and verified."));
      return { public_id: media.public_id, url: media.url };
    } catch (error) {
      const message = error instanceof Error ? error.message : t("بارگذاری تصویر ناموفق بود.", "Image upload failed.");
      setMessage(message);
      throw error;
    }
  }

  async function uploadCover(file?: File) {
    if (!file) return;
    try {
      const media = await uploadMedia(file, "cover");
      setArticle((current) =>
        current
          ? {
              ...current,
              cover_media_id: media.public_id,
              cover_image_url: media.url,
            }
          : current,
      );
      setMessage(t("تصویر جلد بارگذاری و تأیید شد. برای پیوست کردن آن پیش‌نویس را ذخیره کنید.", "Cover uploaded and verified. Save the draft to attach it."));
    } catch (error) {
      setMessage(error instanceof Error ? error.message : t("بارگذاری جلد ناموفق بود.", "Cover upload failed."));
    }
  }

  async function publishArticle() {
    const saved = await saveDraft();
    if (!saved?.id) return;
    setBusy(true);
    try {
      const published = await api<ArticleDraft>(
        `/admin/articles/${saved.id}/publish/`,
        { method: "POST" },
      );
      setArticle(published);
      await loadArticles();
      setMessage(t("مقاله منتشر شد.", "Article published."));
    } catch (error) {
      setMessage(error instanceof Error ? error.message : t("انتشار مقاله انجام نشد.", "Could not publish article."));
    } finally {
      setBusy(false);
    }
  }

  async function unpublishArticle() {
    if (!article?.id) return;
    setBusy(true);
    try {
      const updated = await api<ArticleDraft>(
        `/admin/articles/${article.id}/unpublish/`,
        { method: "POST" },
      );
      setArticle(updated);
      await loadArticles();
      setMessage(t("مقاله از حالت انتشار خارج شد.", "Article unpublished."));
    } catch (error) {
      setMessage(error instanceof Error ? error.message : t("لغو انتشار مقاله انجام نشد.", "Could not unpublish article."));
    } finally {
      setBusy(false);
    }
  }

  async function removeArticle() {
    if (!article?.id || !window.confirm(t("این مقاله برای همیشه حذف شود؟", "Delete this article permanently?"))) return;
    setBusy(true);
    try {
      await api(`/admin/articles/${article.id}/`, { method: "DELETE" });
      setArticle(null);
      await loadArticles();
      setMessage(t("مقاله حذف شد.", "Article deleted."));
    } catch (error) {
      setMessage(error instanceof Error ? error.message : t("حذف مقاله انجام نشد.", "Could not delete article."));
    } finally {
      setBusy(false);
    }
  }

  async function saveCategory(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const data = Object.fromEntries(new FormData(form));
    try {
      const isEditing = Boolean(editingCategory?.id);
      const category = await api<ArticleCategory & { id: number }>(
        "/admin/article-categories/",
        {
          method: isEditing ? "PATCH" : "POST",
          body: JSON.stringify(isEditing ? { ...data, id: editingCategory?.id } : data),
        },
      );
      setCategories((current) => isEditing
        ? current.map((item) => item.id === category.id ? category : item)
        : [...current, category]);
      setArticle((current) =>
        current && current.category.id === category.id
          ? { ...current, category }
          : current,
      );
      form.reset();
      setEditingCategory(null);
      setMessage(isEditing
        ? t("دسته‌بندی به‌روزرسانی شد.", "Category updated.")
        : t("دسته‌بندی ایجاد شد.", "Category created."));
    } catch (error) {
      setMessage(error instanceof Error ? error.message : t("ذخیرهٔ دسته‌بندی انجام نشد.", "Could not save category."));
    }
  }

  async function deleteCategory(category: ArticleCategory) {
    if (!category.id || !window.confirm(t("این دسته‌بندی حذف شود؟ فقط دسته‌بندی‌های بدون مقاله قابل حذف‌اند.", "Delete this category? Only categories without articles can be deleted."))) return;
    try {
      await api("/admin/article-categories/", {
        method: "DELETE",
        body: JSON.stringify({ id: category.id }),
      });
      setCategories((current) => current.filter((item) => item.id !== category.id));
      if (editingCategory?.id === category.id) setEditingCategory(null);
      setMessage(t("دسته‌بندی حذف شد.", "Category deleted."));
    } catch (error) {
      setMessage(error instanceof Error ? error.message : t("حذف دسته‌بندی انجام نشد.", "Could not delete category."));
    }
  }

  if (!user) {
    return <section className="library-page container">{t("در حال بررسی دسترسی به مقاله‌ها…", "Checking article access…")}</section>;
  }

  const canPublish =
    user.role === "super_admin" ||
    user.role === "admin" ||
    Boolean(user.can_publish_articles);

  return (
    <section className="admin-page article-admin container">
      <p className="eyebrow">{t("انتشار", "Publishing")}</p>
      <h1>{t("مدیریت مقاله‌ها", "Article management")}</h1>
      <p className="admin-intro">
        {t("پیش‌نویس‌ها را ذخیره کنید، محتوا را پیش‌نمایش کنید و پس از آماده‌شدن منتشر کنید.", "Save drafts, preview content, then publish when it is ready.")}
      </p>
      <div className="article-admin-actions">
        <Link className="button secondary" href="/admin">{t("داشبورد مدیریت", "Admin dashboard")}</Link>
        <button className="button primary" type="button" onClick={startNewArticle}>
          {t("مقالهٔ تازه", "New article")}
        </button>
      </div>
      {message && <p className="form-message" role="status">{message}</p>}
      <div className="article-admin-layout">
        <aside className="article-admin-list" aria-label={t("مقاله‌ها", "Articles")}>
          <h2>{t("همهٔ مقاله‌ها", "All articles")}</h2>
          {articles.length ? articles.map((item) => (
            <button
              type="button"
              className={article?.id === item.id ? "selected" : ""}
              key={item.id}
              onClick={() => editArticle(item)}
              disabled={busy}
            >
              <strong>{item.title}</strong>
              <span>{t(item.status === "published" ? "منتشرشده" : item.status === "archived" ? "بایگانی‌شده" : "پیش‌نویس", item.status === "published" ? "Published" : item.status === "archived" ? "Archived" : "Draft")} · {item.language === "fa" ? t("دری / فارسی", "Persian / Dari") : t("انگلیسی", "English")}</span>
            </button>
          )) : <p>{t("هنوز مقاله‌ای وجود ندارد.", "No articles yet.")}</p>}
        </aside>
        {article && (
          <form className="article-editor-form" onSubmit={saveDraft}>
            <div className="article-editor-heading">
              <h2>{article.id ? t("ویرایش مقاله", "Edit article") : t("ایجاد مقاله", "Create article")}</h2>
              <span className={`status-pill status-${article.status}`}>{t(article.status === "published" ? "منتشرشده" : article.status === "archived" ? "بایگانی‌شده" : "پیش‌نویس", article.status === "published" ? "Published" : article.status === "archived" ? "Archived" : "Draft")}</span>
            </div>
            <label>{t("عنوان", "Title")}
              <input
                required
                maxLength={500}
                value={article.title}
                onChange={(event) => setArticle({ ...article, title: event.target.value })}
              />
            </label>
            <label>{t("شناسه", "Slug")}
              <input
                value={article.slug}
                onChange={(event) => setArticle({ ...article, slug: event.target.value })}
                placeholder={t("از عنوان ساخته می‌شود", "Generated from the title")}
              />
            </label>
            <label>{t("خلاصه", "Excerpt")}
              <textarea
                maxLength={1000}
                rows={3}
                value={article.excerpt}
                onChange={(event) => setArticle({ ...article, excerpt: event.target.value })}
              />
            </label>
            <div className="editor-form-grid">
              <label>{t("زبان", "Language")}
                <select
                  value={article.language}
                  onChange={(event) => setArticle({ ...article, language: event.target.value as "fa" | "en" })}
                >
                  <option value="fa">{t("دری / فارسی", "Persian / Dari")}</option>
                  <option value="en">{t("انگلیسی", "English")}</option>
                </select>
              </label>
              <fieldset className="article-category-picker">
                <legend>{t("دسته‌بندی‌ها (انتخاب چندگانه)", "Categories (select multiple)")}</legend>
                {categories.map((category) => {
                  const selected = (article.categories?.length ? article.categories : [article.category]).some((item) => item.slug === category.slug);
                  return <label key={category.slug}><input type="checkbox" checked={selected} onChange={(event) => {
                    const current = article.categories?.length ? article.categories : [article.category];
                    const next = event.target.checked ? [...current.filter((item) => item.slug !== category.slug), category] : current.filter((item) => item.slug !== category.slug);
                    setArticle({ ...article, categories: next, category: next[0] ?? article.category });
                  }} />{categoryLabel(category, en ? "en" : "fa")}</label>;
                })}
              </fieldset>
            </div>
            <label>{t("برچسب‌ها، جداشده با ویرگول", "Tags, separated by commas")}
              <input value={tagNames} onChange={(event) => setTagNames(event.target.value)} />
            </label>
            <label className="article-check">
              <input
                type="checkbox"
                checked={article.featured}
                onChange={(event) => setArticle({ ...article, featured: event.target.checked })}
              />
              {t("مقالهٔ ویژه", "Featured article")}
            </label>
            <label>{t("تصویر جلد", "Cover image")}
              <input
                type="file"
                accept="image/jpeg,image/png,image/webp"
                onChange={(event) => {
                  void uploadCover(event.target.files?.[0]);
                  event.target.value = "";
                }}
              />
            </label>
            {article.cover_image_url && (
              // eslint-disable-next-line @next/next/no-img-element
              <img className="article-cover-preview" src={article.cover_image_url} alt={t("تصویر جلد فعلی", "Current cover")} />
            )}
            <section className="editor-section">
              <div className="editor-section-title">
                <h3>{t("محتوای مقاله", "Article content")}</h3>
                <button type="button" onClick={() => setPreview(!preview)}>
                  {preview ? t("ادامهٔ ویرایش", "Continue editing") : t("پیش‌نمایش", "Preview")}
                </button>
              </div>
              {preview ? (
                <div className="article-prose article-preview">
                  <ArticleContent content={content as Record<string, unknown>} />
                </div>
              ) : (
                <RichTextEditor
                  key={article.id || "new"}
                  content={content}
                  onChange={setContent}
                  onUploadImage={uploadInlineImage}
                  disabled={busy}
                />
              )}
            </section>
            <section className="editor-section">
              <h3>{t("جست‌وجو و اشتراک‌گذاری", "Search and sharing")}</h3>
              <label>{t("عنوان سئو", "SEO title")}
                <input
                  maxLength={160}
                  value={article.seo_title ?? ""}
                  onChange={(event) => setArticle({ ...article, seo_title: event.target.value })}
                />
              </label>
              <label>{t("توضیحات سئو", "SEO description")}
                <textarea
                  maxLength={320}
                  rows={2}
                  value={article.seo_description ?? ""}
                  onChange={(event) => setArticle({ ...article, seo_description: event.target.value })}
                />
              </label>
            </section>
            <div className="article-form-actions">
              <button className="button secondary" type="submit" disabled={busy}>{t("ذخیرهٔ پیش‌نویس", "Save draft")}</button>
              {canPublish && (
                article.status === "published" ? (
                  <button className="button secondary" type="button" disabled={busy} onClick={unpublishArticle}>{t("لغو انتشار", "Unpublish")}</button>
                ) : (
                  <button className="button primary" type="button" disabled={busy} onClick={publishArticle}>{t("انتشار", "Publish")}</button>
                )
              )}
              {article.id > 0 && (
                <button className="danger-button" type="button" disabled={busy} onClick={removeArticle}>{t("حذف", "Delete")}</button>
              )}
            </div>
          </form>
        )}
      </div>
      {(user.role === "super_admin" || user.role === "admin") && (
      <section className="category-editor">
        <h2>{t("دسته‌بندی مقاله‌ها", "Article categories")}</h2>
        <p>{t("دسته‌بندی‌ها از اینجا مدیریت می‌شوند و در وب‌سایت عمومی نمایش داده می‌شوند.", "Manage article categories here. They are also available on the public website.")}</p>
        <form key={editingCategory?.id ?? "new-category"} onSubmit={saveCategory}>
          <label>{t("نام اصلی", "Default name")}<input name="name" required maxLength={120} defaultValue={editingCategory?.name ?? ""} placeholder={t("نام دسته‌بندی", "Category name")} /></label>
          <label>{t("نام انگلیسی", "English name")}<input name="name_en" required maxLength={120} defaultValue={editingCategory?.name_en ?? ""} /></label>
          <label>{t("نام فارسی", "Persian name")}<input name="name_fa" required maxLength={120} dir="rtl" defaultValue={editingCategory?.name_fa ?? ""} /></label>
          <label>{t("توضیحات اصلی", "Default description")}<input name="description" defaultValue={editingCategory?.description ?? ""} /></label>
          <label>{t("توضیح انگلیسی", "English description")}<input name="description_en" defaultValue={editingCategory?.description_en ?? ""} /></label>
          <label>{t("توضیح فارسی", "Persian description")}<input name="description_fa" dir="rtl" defaultValue={editingCategory?.description_fa ?? ""} /></label>
          <div className="article-form-actions">
            <button className="button secondary">{editingCategory ? t("ذخیرهٔ تغییرات", "Save changes") : t("افزودن دسته‌بندی", "Add category")}</button>
            {editingCategory && <button type="button" className="button secondary" onClick={() => setEditingCategory(null)}>{t("لغو", "Cancel")}</button>}
          </div>
        </form>
        <div className="category-chips">{categories.map((category) => (
          <span key={category.slug}>
            {categoryLabel(category, en ? "en" : "fa")}
            <button type="button" onClick={() => setEditingCategory(category)}>{t("ویرایش", "Edit")}</button>
            <button type="button" onClick={() => void deleteCategory(category)}>{t("حذف", "Delete")}</button>
          </span>
        ))}</div>
      </section>
      )}
    </section>
  );
}
