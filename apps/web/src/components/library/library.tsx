"use client";

import { useTranslations } from "next-intl";
import { useEffect, useRef, useState } from "react";
import { Field, Form } from "@/components/form";
import { Passage } from "@/components/library/passage";
import { Scene } from "@/components/sky/scene";
import { api, SHELVES, type Book, type Found, type Shelf } from "@/lib/api";
import { useAction } from "@/lib/use-action";

const MOST = 100; // the API gives no more than its 100 best matches
type Shown = Found & { query: string; shelf: Shelf; page: number };

export function LibrarySearch() {
  const t = useTranslations();
  const action = useAction();
  const [query, setQuery] = useState("");
  const [shelf, setShelf] = useState<Shelf>("jyotish");
  const [shown, setShown] = useState<Shown | null>(null);

  const search = async (wanted: string) =>
    setShown({ ...(await api.search(wanted, shelf, 1)), query: wanted, shelf, page: 1 });
  const more = async (last: Shown) => {
    const next = await api.search(last.query, last.shelf, last.page + 1);
    setShown({ ...last, page: last.page + 1, passages: [...last.passages, ...next.passages] });
  };

  return (
    <>
      <Scene instrument>
        <div className="page scene-title">
          <h1>{t("features.library.name")}</h1>
          <p className="mt-3 max-w-[40ch] text-xl">{t("library.intro")}</p>
        </div>
      </Scene>
      <div className="page grid gap-x-16 gap-y-14 pt-8 lg:grid-cols-[20rem_1fr]">
        <div>
          <Form action={action} submit={t("library.submit")} onSubmit={() => search(query)}>
            <Field
              label={t("library.query")} hint={t("library.queryHint")} name="query" type="search" enterKeyHint="search"
              minLength={2} maxLength={200} required value={query} onChange={(e) => setQuery(e.target.value)}
            />
            <fieldset>
              <legend className="mb-1 font-semibold">{t("library.shelf")}</legend>
              <div className="choice">
                {SHELVES.map((s) => (
                  <label key={s}>
                    <input type="radio" name="shelf" value={s} checked={s === shelf} onChange={() => setShelf(s)} />
                    {t(`library.shelves.${s}`)}
                  </label>
                ))}
              </div>
            </fieldset>
          </Form>
          <h2 className="mt-10 text-lg">{t("library.try")}</h2>
          <ul className="mt-3 flex flex-wrap gap-2">
            {(t.raw(`library.examples.${shelf}`) as string[]).map((example) => (
              <li key={example}>
                <button
                  type="button" className="button button-quiet" disabled={action.busy}
                  onClick={() => {
                    setQuery(example);
                    void action.run(() => search(example));
                  }}
                >
                  {example}
                </button>
              </li>
            ))}
          </ul>
        </div>
        <div className="flex flex-col gap-14">
          <div aria-live="polite">
            {shown && <Results shown={shown} busy={action.busy} more={() => void action.run(() => more(shown))} />}
          </div>
          <section className="notice max-w-[44rem]">
            <h2 className="text-2xl">{t("library.noticeTitle")}</h2>
            <p className="mt-2">{t("library.notice")}</p>
          </section>
          <Books shelf={shelf} />
        </div>
      </div>
    </>
  );
}

function Results({ shown, busy, more }: { shown: Shown; busy: boolean; more: () => void }) {
  const t = useTranslations("library");
  const heading = useRef<HTMLHeadingElement>(null);
  const { query, shelf, total, passages, all_words } = shown;

  useEffect(() => heading.current?.focus(), [query, shelf]);

  return (
    <section>
      <h2 ref={heading} tabIndex={-1} className="text-3xl leading-tight font-extrabold sm:text-4xl">
        {t(total === MOST ? "foundMost" : "found", { count: total })}
      </h2>
      <p className="mt-2 text-xl break-words">{t("for", { query, shelf: t(`shelves.${shelf}`) })}</p>
      {total === 0 ? <p className="mt-2">{t("none")}</p> : !all_words && <p className="note mt-4 w-fit">{t("some")}</p>}
      {total > 0 && (
        <ol className="mt-6 divide-y divide-line border-y border-line">
          {passages.map((passage, i) => (
            <li key={i} className="py-6" data-passage={passage.book.slug}>
              <Passage passage={passage} />
            </li>
          ))}
        </ol>
      )}
      {passages.length < total && (
        <button type="button" className="button button-quiet mt-6" disabled={busy} onClick={more}>
          {t("more")}
        </button>
      )}
    </section>
  );
}

function Books({ shelf }: { shelf: Shelf }) {
  const t = useTranslations("library");
  const [books, setBooks] = useState<Book[]>([]);
  useEffect(() => {
    api.books().then(setBooks, () => {}); // the search says so if the service is down
  }, []);
  const here = books.filter((book) => book.shelf === shelf);
  if (!here.length) return null;
  return (
    <section>
      <h2>{t("booksTitle")}</h2>
      <p className="mt-2">{t("booksNote")}</p>
      <ul className="mt-5 grid gap-x-10 gap-y-4 sm:grid-cols-2">
        {here.map((book) => (
          <li key={book.slug}>
            <a href={book.url} className="link text-lg font-bold" target="_blank" rel="noreferrer" lang="en">
              {book.title}
            </a>
            <span className="block text-sm text-soft" lang="en">
              {[book.author, book.translator, book.year].filter(Boolean).join(", ")}
            </span>
          </li>
        ))}
      </ul>
    </section>
  );
}
