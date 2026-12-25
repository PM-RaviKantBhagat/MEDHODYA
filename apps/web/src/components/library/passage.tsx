"use client";

import { useTranslations } from "next-intl";
import type { Book, Passage as Found } from "@/lib/api";

/** Which book and page, and a link to the scan, so that anyone can check what the computer read. */
export function Citation({ book, page, url }: { book: Book; page: number | null; url: string }) {
  const t = useTranslations("library");
  const { title, author, translator, year } = book;
  const cited = translator ? t("citeBy", { title, author, translator, year: String(year) }) : t("cite", { title, author, year: String(year) });
  const line = t("citedPage", { cited, page: page ? t("page", { page }) : t("noPage") });
  return (
    <p className="text-sm">
      {line}{" "}
      <a href={url} className="link inline-block" target="_blank" rel="noreferrer">
        {t("scan")}
      </a>
    </p>
  );
}

export function Passage({ passage }: { passage: Found }) {
  return (
    <figure>
      <blockquote lang="en" className="max-w-[62ch] whitespace-pre-line">
        {passage.parts.map((part, i) => (part.found ? <mark key={i}>{part.text}</mark> : part.text))}
      </blockquote>
      <figcaption className="mt-3">
        <Citation book={passage.book} page={passage.page} url={passage.page_url} />
      </figcaption>
    </figure>
  );
}
