"use client";

import { useLocale, useTranslations } from "next-intl";
import { useId, useRef, useState, type KeyboardEvent } from "react";
import { api, type Place } from "@/lib/api";
import { errorKey, type ErrorKey } from "@/lib/errors";

const WAIT_MS = 200;

export function usePlaceName() {
  const locale = useLocale();
  const countries = new Intl.DisplayNames([locale], { type: "region" });
  return (place: Place) => {
    const [name, region] =
      locale === "hi"
        ? [place.name_hi ?? place.name, place.region_hi ?? place.region]
        : [place.name, place.region];
    return [...new Set([name, region, countries.of(place.country)])].filter(Boolean).join(", ");
  };
}

/** A search box with a list, following the ARIA combobox pattern. */
export function PlaceField({ chosen, onChoose, label }: {
  chosen: Place | null;
  onChoose: (place: Place | null) => void;
  /** Left out for a place of birth. */
  label?: string;
}) {
  const t = useTranslations();
  const id = useId();
  const nameOf = usePlaceName();
  const name = label ?? t("kundli.place");
  const [typed, setTyped] = useState(chosen ? nameOf(chosen) : "");
  const [found, setFound] = useState<Place[] | null>(null);
  const [active, setActive] = useState(0);
  const [problem, setProblem] = useState<ErrorKey | null>(null);
  const latest = useRef(0);
  const open = found !== null && found.length > 0;
  const highlighted = found?.[active];

  function search(query: string) {
    setTyped(query);
    onChoose(null);
    setProblem(null);
    const request = ++latest.current;
    if (query.trim().length < 2) return setFound(null);
    setTimeout(async () => {
      if (request !== latest.current) return; // more was typed
      try {
        const places = await api.places(query.trim().slice(0, 80));
        if (request !== latest.current) return;
        setFound(places);
        setActive(0);
      } catch (error) {
        if (request === latest.current) setProblem(errorKey(error));
      }
    }, WAIT_MS);
  }

  function choose(place: Place) {
    latest.current++;
    onChoose(place);
    setTyped(nameOf(place));
    setFound(null);
  }

  function onKeyDown(event: KeyboardEvent) {
    if (!open) return;
    const step = { ArrowDown: 1, ArrowUp: -1 }[event.key];
    if (step) setActive((active + step + found.length) % found.length);
    else if (event.key === "Enter" && highlighted) choose(highlighted);
    else if (event.key === "Escape") setFound(null);
    else return;
    event.preventDefault();
  }

  return (
    <div>
      <label htmlFor={id} className="mb-2 block text-xl font-bold">
        {name}
      </label>
      <input
        id={id}
        className="field"
        role="combobox"
        aria-expanded={open}
        aria-controls={`${id}-list`}
        aria-autocomplete="list"
        aria-activedescendant={open ? `${id}-${active}` : undefined}
        aria-describedby={`${id}-hint`}
        autoComplete="off"
        spellCheck={false}
        required
        value={typed}
        onChange={(e) => search(e.target.value)}
        onKeyDown={onKeyDown}
        onBlur={() => open && setFound(null)}
      />
      <ul
        id={`${id}-list`}
        role="listbox"
        aria-label={name}
        hidden={!open}
        className="mt-1 overflow-hidden rounded-xl bg-raised"
      >
        {found?.map((place, i) => (
          <li
            key={place.id}
            id={`${id}-${i}`}
            role="option"
            aria-selected={i === active}
            className="flex min-h-11 cursor-pointer items-center px-4 py-1.5 hover:bg-line aria-selected:bg-haldi aria-selected:font-semibold aria-selected:text-ink"
            onPointerDown={(e) => e.preventDefault()} // keeps the focus, and so the list, in place
            onClick={() => choose(place)}
          >
            {nameOf(place)}
          </li>
        ))}
      </ul>
      <p role="status" className={found?.length === 0 ? "mt-1 font-semibold" : "sr-only"}>
        {found && t("kundli.placesFound", { count: found.length })}
      </p>
      {problem && (
        <p role="alert" className="note mt-2">
          {t(`errors.${problem}`)}
        </p>
      )}
      {!chosen && (
        <p id={`${id}-hint`} className="mt-1 text-sm text-soft">
          {t("kundli.placeHint")}
        </p>
      )}
    </div>
  );
}
