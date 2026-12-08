"use client";

import Link from "next/link";
import Image from "next/image";
import { useMemo, useState } from "react";
import { useLocale } from "@/i18n/locale-context";
import type { Book, Category } from "@/lib/catalog";
import type { Article } from "@/lib/articles";

type Props = {
  books: Book[];
  bookCount: number;
  categories: Category[];
  articles: Article[];
  articleCount: number;
};

const copy = {
  fa: {
    nav: ["کتابخانه", "کتاب‌ها", "مقالات", "دسته‌بندی‌ها", "درباره ما"],
    join: "عضویت در کتابخانه", badge: "کتابخانه • کتاب • ایده",
    hero: "هر برگ،|یک جهان دانش", heroSub: "Each leaf, a world of knowledge.",
    heroPara: "کتاب، مطالعه، روانشناسی، اقتصاد، علوم کامپیوتر و ادبیات. هر هفته یک کتاب و یک ایده تازه.",
    explore: "کاوش در کتابخانه", readArticles: "خواندن مقالات",
    curated: "محتوای گزینش‌شده", oneIdea: "هر روز یک ایده", pace: "با سرعت خودت بخوان",
    stats: ["کتاب در کتابخانه", "مقاله منتشرشده", "حوزه‌های دانش", "همیشه در دسترس"],
    choose: "یک مسیر را انتخاب کن", learn: "چه چیزی یاد می‌گیرید",
    learnPara: "حوزه‌ای را انتخاب کن و از میان کتاب‌ها و نوشته‌های مرتبط، مسیر یادگیری خودت را بساز.",
    allFields: "همه زمینه‌ها", fieldsShown: "زمینه", start: "شروع با:", viewField: "دیدن این حوزه",
    depthTitle: "عمق، مهم‌تر از سرعت است.", depthPara: "یک موضوع را انتخاب کن. با حوصله بخوان و فردا دوباره به آن برگرد.",
    showAll: "نمایش همه زمینه‌ها", thisWeek: "از کتابخانه", featured: "کتاب‌هایی برای کشف",
    featuredPara: "آثاری از مجموعه برگ دانش؛ برای خواندن، اندیشیدن و ساختن ایده‌های تازه.",
    readBook: "مشاهده کتاب", noBooks: "هنوز کتابی در این مجموعه منتشر نشده است.",
    ideaLabel: "ایده هفته", quote: "«خواننده، پیش از مرگ، هزار زندگی را زندگی می‌کند.»",
    ideaPara: "خواندن فرار نیست. تمرین است؛ برای تصمیم‌هایی که هنوز نگرفته‌ایم، گفت‌وگوهایی که هنوز نداشته‌ایم و نسخه‌هایی از خودمان که هنوز نشده‌ایم.",
    reflection: "یک زندگیِ تنها، یک مجموعه فرصت به ما می‌دهد. یک کتابخانه، فرصت‌های بسیار. در داستان، ترس‌ها و انتخاب‌های دیگری را قرض می‌گیریم. در کتاب‌های غیرداستانی، درس‌های سال‌ها را. بخوان، مکث کن و بپرس این صفحه فردای تو را چطور تغییر می‌دهد.",
    hideReflection: "بستن بازتاب", readFull: "خواندن بازتاب",
    latest: "تازه از دنیای اندیشه", articles: "مقاله‌ها و ایده‌ها",
    articlesPara: "نوشته‌هایی برای گسترش نگاه، پرسیدن سؤال‌های بهتر و پیوند دادن دانش با زندگی روزمره.",
    allArticles: "همه مقاله‌ها", noArticles: "هنوز مقاله‌ای منتشر نشده است.",
    practice: "یک تمرین ساده", how: "برگ دانش چگونه کار می‌کند",
    howPara: "بدون شلوغی. بدون فشار. مسیری روشن از کنجکاوی تا فهم.",
    steps: [["یک موضوع انتخاب کن", "حوزه‌ای را پیدا کن که با پرسش، کار یا کنجکاوی‌ات هماهنگ است."], ["بخوان و کشف کن", "کتاب‌ها و مقاله‌ها را با تمرکز بخوان و برای فکر کردن وقت بگذار."], ["هر روز یک ایده تازه", "یک ایده را با خودت جلو ببر. دوباره به آن برگرد و در عمل به کار بگیر."]],
    newsletterTitle: "به جمع خوانندگان برگ دانش بپیوند",
    newsletterPara: "حساب رایگان بساز، کتابخانه را کاوش کن و مسیر مطالعه‌ات را ادامه بده.",
    register: "ساخت حساب رایگان", footerAbout: "کتابخانه‌ای برای ذهن‌های کنجکاو. کتاب‌ها و ایده‌ها را به فضایی روشن برای یادگیری و کشف پیوند می‌دهیم.",
    exploreLabel: "کاوش", fieldsLabel: "حوزه‌ها", copyright: "© ۱۴۰۵ برگ دانش. همهٔ حقوق محفوظ است.",
    menu: "منو", home: "خانه", library: "کتابخانه", categories: "دسته‌ها", menuOpen: "باز کردن منو",
    noCategories: "دسته‌بندی‌ها به‌زودی اضافه می‌شوند.", readMore: "ادامه مطلب",
  },
  en: {
    nav: ["Library", "Books", "Articles", "Categories", "About"],
    join: "Join Library", badge: "LIBRARY • BOOKS • IDEAS",
    hero: "Each leaf,|a world of knowledge", heroSub: "هر برگ، یک جهان دانش",
    heroPara: "Books, reading, psychology, economics, computer science and literature. One new book and one new idea every week.",
    explore: "Explore the Library", readArticles: "Read Articles",
    curated: "Thoughtfully selected", oneIdea: "One idea a day", pace: "Read at your pace",
    stats: ["Books in the library", "Published articles", "Knowledge fields", "Always available"],
    choose: "CHOOSE A PATH", learn: "Explore knowledge fields",
    learnPara: "Choose a field and build your own learning path through related books and articles.",
    allFields: "All fields", fieldsShown: "fields", start: "Start with:", viewField: "Explore this field",
    depthTitle: "Depth matters more than speed.", depthPara: "Choose a subject. Read with care. Return to it tomorrow.",
    showAll: "Show all fields", thisWeek: "FROM THE LIBRARY", featured: "Books worth discovering",
    featuredPara: "Selected works from BargDanesh — to read, reflect on, and turn into new ideas.",
    readBook: "View book", noBooks: "No books have been published in this collection yet.",
    ideaLabel: "IDEA OF THE WEEK", quote: "“A reader lives a thousand lives before he dies.”",
    ideaPara: "Reading is not escape. It is rehearsal — for decisions we have not yet made, conversations we have not yet had, and versions of ourselves we have not yet met.",
    reflection: "A single life gives us one set of chances. A library gives us many. In fiction, we borrow another person's fears and choices. In nonfiction, we borrow the lessons of years. Read, pause, and ask what this page changes about tomorrow.",
    hideReflection: "Hide reflection", readFull: "Read reflection",
    latest: "FRESH IDEAS", articles: "Articles and ideas",
    articlesPara: "Writing to widen perspective, ask better questions, and connect knowledge with everyday life.",
    allArticles: "All articles", noArticles: "No articles have been published yet.",
    practice: "A SIMPLE PRACTICE", how: "How BargDanesh Works",
    howPara: "No noise. No pressure. A clear path from curiosity to understanding.",
    steps: [["Choose a subject", "Find a field that matches your question, your work, or your curiosity."], ["Read and discover", "Explore books and articles with focus — and leave room to think."], ["Grow one idea a day", "Carry one idea forward. Revisit it and put it into practice."]],
    newsletterTitle: "Join the BargDanesh reading community",
    newsletterPara: "Create a free account, explore the library, and continue your reading journey.",
    register: "Create a free account", footerAbout: "A library for curious minds. We bring books and ideas together in a clear space for learning and discovery.",
    exploreLabel: "EXPLORE", fieldsLabel: "FIELDS", copyright: "© 2026 BargDanesh. All rights reserved.",
    menu: "Menu", home: "Home", library: "Library", categories: "Categories", menuOpen: "Open menu",
    noCategories: "Knowledge fields will be added soon.", readMore: "Read more",
  },
} as const;

const fallbackFields = [
  { slug: "psychology", name: { fa: "روانشناسی", en: "Psychology" }, icon: "Ψ", description: { fa: "توجه، عادت و احساس؛ و تأثیر آن‌ها بر انتخاب‌های روزمره.", en: "Attention, habits, and emotion — and how they shape everyday choices." } },
  { slug: "economics", name: { fa: "اقتصاد", en: "Economics" }, icon: "$", description: { fa: "بازار، پول و انگیزه‌ها را با زبانی روشن کشف کن.", en: "Explore markets, money, and incentives without jargon." } },
  { slug: "computer-science", name: { fa: "علوم کامپیوتر", en: "Computer Science" }, icon: "<>", description: { fa: "مبانی کدنویسی، سیستم‌ها و تفکر منطقی.", en: "Foundations in code, systems, and logical thinking." } },
  { slug: "literature", name: { fa: "ادبیات", en: "Literature" }, icon: "✦", description: { fa: "داستان‌هایی برای گسترش زبان، حافظه و تخیل.", en: "Stories that widen language, memory, and imagination." } },
  { slug: "general-knowledge", name: { fa: "دانش عمومی", en: "General Knowledge" }, icon: "○", description: { fa: "ایده‌هایی از علم، تاریخ و زندگی روزمره.", en: "Curious ideas from science, history, and daily life." } },
];

function fieldIcon(name: string) {
  const value = name.toLowerCase();
  if (value.includes("psych") || value.includes("روان")) return "Ψ";
  if (value.includes("econ") || value.includes("اقتصاد")) return "$";
  if (value.includes("computer") || value.includes("کامپیوتر") || value.includes("فناوری")) return "<>";
  if (value.includes("liter") || value.includes("ادب")) return "✦";
  return "◈";
}

export default function BargDaneshHome({ books, bookCount, categories, articles, articleCount }: Props) {
  const locale = useLocale();
  const fa = locale === "fa";
  const t = copy[locale];
  const [selectedField, setSelectedField] = useState("all");
  const [reflectionOpen, setReflectionOpen] = useState(false);
  const fields = useMemo(() => categories.length
    ? categories.map((category) => ({
        slug: category.slug,
        name: category.name,
        description: category.description,
        count: category.book_count,
        icon: fieldIcon(category.name),
      }))
    : fallbackFields.map((field) => ({
        slug: field.slug,
        name: field.name[locale],
        description: field.description[locale],
        count: undefined as number | undefined,
        icon: field.icon,
      })), [categories, locale]);
  const visibleFields = fields.filter((field) => selectedField === "all" || field.slug === selectedField);
  const fieldLabel = (name: string | { fa: string; en: string }) => typeof name === "string" ? name : name[locale];

  return (
    <main id="top" className="bd-home">
      <section className="bd-hero bd-container">
        <div className="bd-hero-grid">
          <div className="bd-hero-copy">
            <p className="bd-badge"><span aria-hidden="true">✧</span>{t.badge}</p>
            <h1>{t.hero.split("|").map((line, index) => <span key={line}>{line}{index === 0 && <br />}</span>)}</h1>
            <p className="bd-hero-sub">{t.heroSub}</p>
            <p className="bd-hero-text">{t.heroPara}</p>
            <div className="bd-hero-actions">
              <Link href="/books" className="bd-button bd-button-primary">{t.explore}<span aria-hidden="true">↗</span></Link>
              <Link href="/articles" className="bd-button bd-button-outline">{t.readArticles}</Link>
            </div>
            <div className="bd-hero-points">
              <span><b aria-hidden="true">✦</b>{t.curated}</span>
              <span><b aria-hidden="true">✧</b>{t.oneIdea}</span>
              <span><b aria-hidden="true">◷</b>{t.pace}</span>
            </div>
          </div>
          <div className="bd-logo-card">
            <div className="bd-est"><span />{fa ? "برای خوانندگان کنجکاو" : "EST. FOR CURIOUS READERS"}</div>
            {/* The stacked logo is the exact v2 asset used in the supplied reference HTML. */}
            <Image src="/branding/bargdanesh_logo_v2_cutout.png" alt="برگ دانش — BargDanesh" className="bd-stacked-logo" width={1920} height={1280} priority />
            <div className="bd-gold-rule" />
            <div className="bd-logo-caption">
              <div><strong>{fa ? "دانش، برگ به برگ" : "Knowledge, leaf by leaf."}</strong><span>{fa ? "Knowledge, leaf by leaf." : "هر برگ، یک جهان دانش"}</span></div>
              <span className="bd-leaf-mark" aria-hidden="true">✧</span>
            </div>
          </div>
        </div>
        <dl className="bd-stats">
          {[{ value: String(bookCount), label: t.stats[0] }, { value: String(articleCount), label: t.stats[1] }, { value: String(categories.length || fields.length), label: t.stats[2] }, { value: "24/7", label: t.stats[3] }].map((item) => (
            <div key={item.label}><dt>{item.label}</dt><dd>{item.value}</dd></div>
          ))}
        </dl>
      </section>

      <section id="categories" className="bd-fields-section">
        <div className="bd-container">
          <div className="bd-section-heading">
            <div><p className="bd-kicker">{t.choose}</p><h2>{t.learn}</h2><p>{t.learnPara}</p></div>
            <div className="bd-field-count"><strong>{visibleFields.length}</strong> {t.fieldsShown}</div>
          </div>
          <div className="bd-field-filters" role="group" aria-label={t.learn}>
            <button type="button" aria-pressed={selectedField === "all"} onClick={() => setSelectedField("all")} className={selectedField === "all" ? "active" : ""}>{t.allFields}</button>
            {fields.map((field) => <button type="button" key={field.slug} aria-pressed={selectedField === field.slug} onClick={() => setSelectedField(field.slug)} className={selectedField === field.slug ? "active" : ""}>{fieldLabel(field.name)}</button>)}
          </div>
          {visibleFields.length ? <div className="bd-field-grid">
            {visibleFields.map((field) => (
              <article className="bd-field-card" key={field.slug}>
                <div className="bd-field-top"><span className="bd-field-icon">{field.icon}</span><span className="bd-field-count-pill">{typeof field.count === "number" ? field.count : "Explore"}</span></div>
                <h3>{fieldLabel(field.name)}</h3><p>{field.description || t.learnPara}</p>
                <div className="bd-gold-rule" />
                <Link href={`/books?category=${encodeURIComponent(field.slug)}`} className="bd-text-link">{t.viewField}<span aria-hidden="true">↗</span></Link>
              </article>
            ))}
          </div> : <p className="bd-empty">{t.noCategories}</p>}
          {selectedField !== "all" && <div className="bd-depth-card"><span aria-hidden="true">✧</span><div><strong>{t.depthTitle}</strong><p>{t.depthPara}</p></div><button type="button" onClick={() => setSelectedField("all")}>{t.showAll}</button></div>}
        </div>
      </section>

      <section id="books" className="bd-container bd-books-section">
        <div className="bd-section-heading bd-section-heading-compact">
          <div><p className="bd-kicker">{t.thisWeek}</p><h2>{t.featured}</h2></div>
          <p>{t.featuredPara}</p>
        </div>
        {books.length ? <div className="bd-book-grid">
          {books.slice(0, 3).map((book, index) => (
            <article className="bd-book-card" key={book.slug}>
              <Link href={`/books/${book.slug}`} className={`bd-book-cover bd-book-tone-${index + 1}`} aria-label={book.title}>
                {book.cover_image_url ? <Image src={book.cover_image_url} alt="" width={600} height={800} unoptimized /> : <span className="bd-book-cover-placeholder">{book.title.slice(0, 1)}</span>}
                <span className="bd-book-cover-meta">{book.categories[0]?.name || (fa ? "برگ دانش" : "BargDanesh")}</span>
              </Link>
              <div className="bd-book-info"><p className="bd-book-category">{book.language === "fa" ? "دری / فارسی" : book.language === "en" ? "English" : "Other"}</p>
                <h3><Link href={`/books/${book.slug}`}>{book.title}</Link></h3>
                <p className="bd-book-author">{book.authors.map((author) => author.name).join("، ")}</p>
                {book.description && <p className="bd-book-description">{book.description}</p>}
                <Link href={`/books/${book.slug}`} className="bd-text-link">{t.readBook}<span aria-hidden="true">↗</span></Link>
              </div>
            </article>
          ))}
        </div> : <div className="bd-empty"><p>{t.noBooks}</p><Link href="/books" className="bd-text-link">{t.explore}<span aria-hidden="true">↗</span></Link></div>}
      </section>

      <section id="idea" className="bd-container bd-idea-section">
        <div className="bd-idea-card">
          <span className="bd-idea-symbol" aria-hidden="true">❝</span>
          <p className="bd-kicker">{t.ideaLabel}</p>
          <blockquote>{t.quote}</blockquote>
          <div className="bd-idea-bottom"><p>{t.ideaPara}</p><button type="button" onClick={() => setReflectionOpen((open) => !open)} aria-expanded={reflectionOpen}>{reflectionOpen ? t.hideReflection : t.readFull}<span aria-hidden="true">↗</span></button></div>
          {reflectionOpen && <p className="bd-reflection">{t.reflection}</p>}
        </div>
      </section>

      <section id="articles" className="bd-articles-section">
        <div className="bd-container">
          <div className="bd-section-heading bd-section-heading-compact">
            <div><p className="bd-kicker">{t.latest}</p><h2>{t.articles}</h2></div>
            <div className="bd-articles-heading-side"><p>{t.articlesPara}</p><Link href="/articles" className="bd-text-link">{t.allArticles}<span aria-hidden="true">↗</span></Link></div>
          </div>
          {articles.length ? <div className="bd-article-grid">
            {articles.slice(0, 3).map((article) => (
              <Link href={`/articles/${article.slug}`} className="bd-article-card" key={article.slug}>
                <div className="bd-article-cover">{article.cover_image_url ? <Image src={article.cover_image_url} alt="" width={800} height={500} unoptimized /> : <span aria-hidden="true">✦</span>}</div>
                <p className="bd-article-meta">{article.category.name}{article.featured ? " · Featured" : ""}</p>
                <h3>{article.title}</h3>
                {article.excerpt && <p className="bd-article-excerpt">{article.excerpt}</p>}
                <span className="bd-text-link">{t.readMore}<span aria-hidden="true">↗</span></span>
              </Link>
            ))}
          </div> : <div className="bd-empty"><p>{t.noArticles}</p><Link href="/articles" className="bd-text-link">{t.allArticles}<span aria-hidden="true">↗</span></Link></div>}
        </div>
      </section>

      <section id="library" className="bd-how-section">
        <div className="bd-container">
          <div className="bd-how-intro"><p className="bd-kicker">{t.practice}</p><h2>{t.how}</h2><p>{t.howPara}</p></div>
          <ol className="bd-steps">
            {t.steps.map(([title, description], index) => <li key={title}><span>{String(index + 1).padStart(2, "0")}</span><h3>{title}</h3><p>{description}</p><i /></li>)}
          </ol>
        </div>
      </section>

      <section id="newsletter" className="bd-container bd-join-section">
        <div className="bd-join-card"><span className="bd-join-icon" aria-hidden="true">✧</span><h2>{t.newsletterTitle}</h2><p>{t.newsletterPara}</p><Link href="/register" className="bd-button bd-button-primary">{t.register}<span aria-hidden="true">↗</span></Link></div>
      </section>

      <footer id="about" className="bd-footer">
        <div className="bd-container">
          <div className="bd-footer-grid">
            <div className="bd-footer-brand">
              <div className="bd-footer-logo"><Image src="/branding/bargdanesh_logo_circular_cutout.png" alt="" width={100} height={100} /><div><strong>{fa ? "برگ دانش" : "BargDanesh"}</strong><span>{fa ? "BargDanesh" : "برگ دانش"}</span></div></div>
              <p>{t.footerAbout}</p>
            </div>
            <nav aria-label={t.exploreLabel}><h3>{t.exploreLabel}</h3><ul><li><Link href="/books">{t.nav[1]}</Link></li><li><Link href="/articles">{t.nav[2]}</Link></li><li><Link href="/categories">{t.nav[3]}</Link></li><li><Link href="/about">{t.nav[4]}</Link></li></ul></nav>
            <div><h3>{t.fieldsLabel}</h3><ul>{fields.slice(0, 4).map((field) => <li key={field.slug}>{fieldLabel(field.name)}</li>)}</ul></div>
          </div>
          <div className="bd-footer-bottom"><p>{t.copyright}</p><p>{fa ? "هر برگ، یک جهان دانش" : "Each leaf, a world of knowledge."}</p></div>
        </div>
      </footer>
    </main>
  );
}
