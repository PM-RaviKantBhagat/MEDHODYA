import type { Messages } from "next-intl";
import { AppError, type ErrorKey } from "./errors";
import { supabase } from "./supabase";
import type { Locale } from "@/i18n/routing";

export type Purpose = "terms" | "adult_declaration" | "birth_data_storage" | "ai_processing" | "saved_preferences";
export type Me = {
  id: string;
  email: string | null;
  display_name: string | null;
  preferred_language: Locale;
  consents_needed: Purpose[];
};
export type Consents = {
  notice_version: string;
  needed: Purpose[];
  history: { purpose: Purpose; granted: boolean; notice_version: string; created_at: string }[];
};

export type Place = {
  id: number;
  name: string;
  name_hi: string | null;
  region: string | null;
  region_hi: string | null;
  country: string;
  latitude: number;
  longitude: number;
  timezone: string;
};
export type Birth = {
  birth_date: string;
  local_time: string | null;
  accuracy: "exact" | "approximate" | "unknown";
  uncertainty_minutes: number | null;
  fold: 0 | 1 | null;
  latitude: number;
  longitude: number;
  timezone: string;
};
export type Division = "sign" | "d9" | "d10";
type Settled = Division | "nakshatra" | "pada" | "house";
/** A null means the birth time does not settle it. `varies` then lists every value it can take. */
export type Position = Record<Settled, number | null> & {
  degree: number | null;
  retrograde: boolean | null;
  near_boundary: boolean;
  varies: Partial<Record<Settled, number[]>>;
};
export const PLANETS = ["sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn", "rahu", "ketu"] as const;
export type Planet = (typeof PLANETS)[number];
/** The parts of Shadbala, in the order they are shown. */
export const STRENGTHS = ["place", "direction", "time", "course", "motion", "natural", "aspect"] as const;
export type Seven = Exclude<Planet, "rahu" | "ketu">;
export type Period = { lord: Planet; start: string; end: string; periods: Period[] };
export type Dasha = { year_days: number; shift_days: number; periods: Period[] };
/** `planets` is empty when all seven form it. `certain` is false when a rough birth time leaves it open. */
export type Yoga = {
  name: keyof Messages["yogas"]["list"];
  planets: Planet[];
  exceptions: (keyof Messages["yogas"]["exceptions"])[];
  certain: boolean;
  /** Until a Jyotishi approves what the book says of it, a page only names it. */
  approved: boolean;
};
export type Chart = {
  engine_version: string;
  ephemeris_version: string;
  timezone_database_version: string;
  convention_version: string;
  ayanamsa_degrees: number;
  utc: string;
  utc_offset_seconds: number;
  has_birth_time: boolean;
  ascendant: Position | null;
  planets: Record<Planet, Position>;
  dasha: Dasha | null;
  yogas: { rules_version: string; found: Yoga[] } | null;
  ashtakavarga: { rules_version: string; points: Record<Seven, number[]>; totals: number[]; certain: boolean } | null;
  shadbala: {
    rules_version: string;
    planets: Record<Seven, Record<(typeof STRENGTHS)[number] | "total" | "needed", number> & { strong: boolean }>;
    certain: boolean;
  } | null;
  warnings: string[];
};

export type Koota = {
  name: "varna" | "vashya" | "tara" | "yoni" | "graha_maitri" | "gana" | "bhakoot" | "nadi";
  points: number;
  most: number;
  bride: string | number;
  groom: string | number;
  printed_elsewhere: number | null;
};
type MatchedMoon = { sign: number; nakshatra: number; pada: number };
/** `kootas` is empty when a birth time leaves the points open. */
export type Match = {
  rules_version: string;
  convention_version: string;
  lowest: number;
  highest: number;
  bride: MatchedMoon | null;
  groom: MatchedMoon | null;
  kootas: Koota[];
  exceptions: ("nadi_close" | "gana_close" | "gana_friends" | "bhakoot_same_lord" | "bhakoot_friends")[];
};

export type Span = { number: number; start: string; end: string };
export type Window = { start: string; end: string };
export type Panchang = {
  convention_version: string;
  ephemeris_version: string;
  weekday: number;
  sunrise: string;
  sunset: string;
  next_sunrise: string;
  moonrise: string | null;
  moonset: string | null;
  month: { amanta: number; purnimanta: number; adhika: boolean; kshaya: boolean; shaka_year: number; vikram_year: number };
  rahu_kaal: Window;
  gulika: Window;
  yamaganda: Window;
} & Record<"tithi" | "nakshatra" | "yoga" | "karana" | "moon_sign" | "sun_sign", Span[]>;

export const OCCASIONS = ["marriage", "griha_pravesh", "shop", "naming", "first_food", "mundan", "first_letters", "studies"] as const;
export type Occasion = (typeof OCCASIONS)[number];
export type Muhurat = {
  rules_version: string;
  convention_version: string;
  occasion: Occasion;
  /** Only days that have a time. */
  days: {
    date: string;
    weekday: number;
    sunrise: string;
    sunset: string;
    times: (Window & { tithi: number; nakshatra: number })[];
    cautions: ("jupiter_hidden" | "venus_hidden" | "jupiter_simha" | "jupiter_makara" | "jupiter_with_sun")[];
  }[];
  closed: { reason: "sun_sign" | "month" | "adhika" | "kshaya" | "jupiter" | "venus"; first: string; last: string }[];
};

export const SHELVES = ["jyotish", "vedas"] as const;
export type Shelf = (typeof SHELVES)[number];
export type Book = { slug: string; shelf: Shelf; title: string; author: string; translator: string | null; year: number; url: string };
export type Passage = { book: Book; page: number | null; page_url: string; parts: { text: string; found: boolean }[] };
export type Found = { passages: Passage[]; total: number; all_words: boolean };

/** The parts of life a passage can speak of, in the order they are shown. */
export const AREAS = ["nature", "work", "money", "learning", "name", "family", "marriage", "friends", "comfort", "travel"] as const;
export type Area = (typeof AREAS)[number];
export type ReadingPoint = { area: Area; mark: "good" | "hard" | "plain"; text: string; comes: boolean };
type Shares = keyof Messages["readings"]["share"];
export type ReadingPassage = {
  kind: "star" | "sign" | "rising" | "with" | "house" | "seventh" | "dasha";
  planets: Planet[];
  number: number | null;
  standing: keyof Messages["readings"]["standing"] | null;
  /** How much of the good and hard effects comes. Only houses have them. */
  good: Shares | "as_given" | null;
  hard: Shares | "as_given" | null;
  certain: boolean;
  points: ReadingPoint[];
  partly: boolean;
  note: string | null;
  quote: string | null;
  cited: { verse: string; page: number | null; page_url: string }[];
};
type Outlook = "good" | "hard" | "mixed" | "open";
export type ReadingPeriod = { lord: Planet; start: string; end: string; running: boolean; periods: ReadingPeriod[] };
export type ReadingReport = {
  rules_version: string;
  has_birth_time: boolean;
  /** No Jyotishi has approved the rules, so only places in the chart and pages are given. */
  withheld: boolean;
  book: Book;
  hidden: Planet[];
  passages: ReadingPassage[];
  rulers: Partial<
    Record<
      Planet,
      {
        kind: Outlook | null;
        kind_certain: boolean;
        dasha: ReadingPassage | null;
        houses: number[];
        reasons: (keyof Messages["readings"]["reasons"])[];
        tone: Outlook | null;
        companions: Planet[];
      }
    >
  >;
  periods: ReadingPeriod[];
};

/** What a question or a report is about. */
export const TOPICS = ["chart", "dasha", "navamsha", "transits", "career", "marriage", "personal", "family", "education", "finance", "timeline", "outlook"] as const;
export type Topic = (typeof TOPICS)[number];
export type Years = 1 | 5 | 10;
export type Statement = { rule: string; mark: "good" | "hard" | "plain"; text: string; planets: Planet[]; certain: boolean };
export type AppliedRule = {
  id: string;
  version: number;
  tradition: keyof Messages["review"]["traditions"];
  category: string;
  kind: string;
  planets: Planet[];
  number: number | null;
  status: keyof Messages["review"]["status"];
  approved: boolean;
  certain: boolean;
  reviewer: string | null;
  exceptions: string[];
  contradictions: string[];
  source: string;
  verse: string;
  page: number | null;
  page_url: string | null;
};
/** One chart and one topic, in the parts the founder asked for. Words about the person come from approved rules only. */
export type TopicReport = {
  topic: Topic;
  years: number | null;
  birth: { accuracy: Birth["accuracy"]; uncertainty_minutes: number | null; has_time: boolean; shift_days: number | null; warnings: string[] };
  conventions: {
    engine_version: string;
    ephemeris_version: string;
    timezone_database_version: string;
    convention_version: string;
    ayanamsa_degrees: number;
    timezone: string;
    dasha_year_days: number | null;
    input_hash: string;
    calculated_at: string;
  };
  lagna: number | null;
  lagna_d9: number | null;
  placements: {
    planet: Planet;
    sign: number | null;
    house: number | null;
    nakshatra: number | null;
    d9: number | null;
    d10: number | null;
    retrograde: boolean | null;
    certain: boolean;
  }[];
  houses: { house: number; sign: number; lord: Planet; occupants: Planet[] }[];
  divisions: { division: number; ascendant: number; planets: Record<Planet, number>; sensitive: boolean }[];
  divisions_withheld: number[];
  rules: AppliedRule[];
  evidence: { book: Book; page: number | null; page_url: string; text: string }[];
  supporting: Statement[];
  conflicting: Statement[];
  interpretation: Statement[];
  periods: { level: 1 | 2 | 3; lord: Planet; start: string; end: string; running: boolean }[];
  transits: { at: string; planet: Planet; sign: number; retrograde: boolean; from_moon: number | null; from_lagna: number | null }[];
  match: Match | null;
  limits: (keyof Messages["report"]["limits"])[];
  review: { status: "none_approved" | "partly_approved" | "approved" | "no_rules"; approved: number; waiting: number; reviewers: string[] };
  report_version: string;
};

export type TurnKind = "answer" | "boundary" | "help" | "passages" | "nothing" | "ai" | "chart" | "clarify";
export type Turn = {
  kind: TurnKind;
  title: string | null;
  text: string | null;
  /** Worded by the AI from `sources`; `cites` are places in that list, from 1. */
  paragraphs: { text: string; cites: number[] }[];
  sources: { book: Book; page: number | null; page_url: string; text: string | null }[];
  open_page: "kundli" | "marriage" | "panchang" | "muhurat" | "library" | null;
  passages: Passage[];
  related: string[];
  report: TopicReport | null;
  topic: Topic | null;
  years: Years | null;
  offer_chart: boolean;
  choices: Topic[];
};
export type Said = {
  question: string;
  language: Locale;
  before: { question: string; kind: TurnKind; topic: Topic | null; years: Years | null }[];
  birth: Birth | null;
  topic: Topic | null;
  use_ai: boolean;
};
export type Stage = "books" | "chart" | "ai";
export type Complaint = "wrong" | "unclear" | "source" | "unsafe";

/** Reads the answer as it is made. A paragraph arrives once the server has checked it. */
async function chat(said: Said, onStage: (stage: Stage) => void, onParagraph: (p: Turn["paragraphs"][number]) => void): Promise<Turn> {
  const response = await send("POST", "/companion/chat", said);
  const reader = response.body?.pipeThrough(new TextDecoderStream()).getReader();
  let held = "";
  let turn: Turn | null = null;
  while (reader) {
    const { value, done } = await reader.read().catch(() => {
      throw new AppError("network");
    });
    if (done) break;
    const events = (held + value).split("\n\n");
    held = events.pop() ?? "";
    for (const event of events) {
      const [name, data] = event.split("\n");
      const body: unknown = JSON.parse(data?.slice("data: ".length) ?? "null");
      if (name === "event: stage") onStage(body as Stage);
      else if (name === "event: paragraph") onParagraph(body as Turn["paragraphs"][number]);
      else if (name === "event: turn") turn = body as Turn;
    }
  }
  if (!turn) throw new AppError("network"); // cut off before the end
  return turn;
}

export type RuleStatus = keyof Messages["review"]["status"];
export type RuleAction = keyof Messages["review"]["actions"];
export type RuleLine = { area: Area; mark: "good" | "hard" | "plain"; en: string; hi: string };
export type RuleRecord = {
  id: string;
  digest: string;
  version: number;
  status: RuleStatus;
  tradition: keyof Messages["review"]["traditions"];
  shown_to_users: boolean;
  category: string;
  condition: { rule: string; kind?: ReadingPassage["kind"]; planets?: Planet[]; number?: number | null; en?: string; hi?: string };
  needs: string[];
  needs_rules: string[];
  interpretation: RuleLine[];
  passages: { book?: string; scan?: number; page?: number | null; verse: string; url?: string }[];
  edition: { title: string; translator?: string; year?: number };
  quote: string | null;
  support: keyof Messages["review"]["support"];
  partly: boolean;
  exceptions: string[];
  contradictions: string[];
  reviewer: string | null;
  approved_at: string | null;
  history: { action: RuleAction; by: string; at: string; note: string; exception: string; conflicts: string[] }[];
};
export type PageText = { book: Book; page: number | null; page_url: string; text: string };

async function call(method: string, path: string, body?: unknown): Promise<Response> {
  const { data } = await supabase.auth.getSession();
  if (!data.session) throw new AppError("not_signed_in");
  return send(method, path, body, data.session.access_token);
}

async function send(method: string, path: string, body?: unknown, token?: string): Promise<Response> {
  let response: Response;
  try {
    response = await fetch(`${process.env.NEXT_PUBLIC_API_URL ?? ""}/api/v1${path}`, {
      method,
      headers: {
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
        ...(body === undefined ? {} : { "Content-Type": "application/json" }),
      },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new AppError("network");
  }
  if (response.ok) return response;
  const problem = (await response.json().catch(() => null)) as { error?: { code?: ErrorKey } } | null;
  if (token && response.status === 401) await supabase.auth.signOut({ scope: "local" });
  throw new AppError(problem?.error?.code ?? "service_unavailable");
}

export type LifeJourney = {
  timelines: { years: number; direction: "past" | "future"; periods: ReportPeriod[] }[];
};
export type ReportPeriod = { level: "Mahadasha" | "Antardasha"; lord: Planet; start: string; end: string };
export type WorkSource = {
  kind: "tenth" | "navamsa";
  counted_from: "lagna" | "moon" | "sun";
  planet: Seven;
  standing: "own" | "friend" | "enemy" | "neutral";
  sun_exalted: boolean;
  certain: boolean;
};
export type Career = {
  chart: Chart;
  work: { rules_version: string; sources: WorkSource[]; many_ways: boolean } | null;
  /** The chapter speaks of this chart, but no Jyotishi has approved the reading. */
  work_withheld: boolean;
  forecasts: { years: number; periods: ReportPeriod[] }[];
};

export const api = {
  // These work without an account, and never say who is asking.
  places: async (query: string): Promise<Place[]> => (await send("POST", "/places/search", { query })).json(),
  panchang: async (date: string, { latitude, longitude, timezone }: Place): Promise<Panchang> =>
    (await send("POST", "/panchang", { date, latitude, longitude, timezone })).json(),
  muhurat: async (occasion: Occasion, date: string, days: number, { latitude, longitude, timezone }: Place): Promise<Muhurat> =>
    (await send("POST", "/muhurat", { occasion, date, days, latitude, longitude, timezone })).json(),
  chart: async (birth: Birth): Promise<Chart> => (await send("POST", "/charts/calculate", birth)).json(),
  career: async (birth: Birth): Promise<Career> => (await send("POST", "/career-analysis", birth)).json(),
  lifeJourney: async (birth: Birth): Promise<LifeJourney> => (await send("POST", "/life-journey", birth)).json(),
  readings: async (birth: Birth, language: Locale): Promise<ReadingReport> =>
    (await send("POST", "/readings", { birth, language })).json(),
  match: async (bride: Birth, groom: Birth): Promise<Match> => (await send("POST", "/matching", { bride, groom })).json(),
  books: async (): Promise<Book[]> => (await send("GET", "/library/books")).json(),
  search: async (query: string, shelf: Shelf, page: number): Promise<Found> =>
    (await send("POST", "/library/search", { query, shelf, page })).json(),
  report: async (birth: Birth, topic: Topic, language: Locale, years: Years | null, partner: Birth | null): Promise<TopicReport> =>
    (await send("POST", "/reports", { birth, topic, language, years, partner })).json(),
  chat,
  abilities: async (): Promise<{ ai: boolean }> => (await send("GET", "/companion/abilities")).json(),
  feedback: async (kind: TurnKind, helpful: boolean, reason: Complaint | null): Promise<void> =>
    void (await send("POST", "/companion/feedback", { kind, helpful, reason })),
  reviewDesk: async (): Promise<{ traditions: string[]; reviewers: string[]; rules: RuleRecord[] }> =>
    (await send("GET", "/review/rules")).json(),
  reviewPages: async (rule: string): Promise<{ cited: PageText[]; elsewhere: PageText[] }> =>
    (await send("GET", `/review/pages?rule=${encodeURIComponent(rule)}`)).json(),
  rulesMet: async (birth: Birth): Promise<string[]> => (await send("POST", "/review/try", birth)).json(),
  readyQuestions: async (language: Locale): Promise<string[]> =>
    (await send("GET", `/companion/questions?language=${language}`)).json(),
  me: async (): Promise<Me> => (await call("GET", "/me")).json(),
  updateMe: async (changes: { display_name?: string; preferred_language?: Locale }): Promise<Me> =>
    (await call("PATCH", "/me", changes)).json(),
  deleteMe: async (): Promise<void> => void (await call("DELETE", "/me")),
  export: async (): Promise<Blob> => (await call("GET", "/me/export")).blob(),
  consents: async (): Promise<Consents> => (await call("GET", "/me/consents")).json(),
  agree: async (purposes: Purpose[], noticeVersion: string, language: Locale): Promise<Consents> =>
    (
      await call("POST", "/me/consents", {
        purposes,
        granted: true,
        notice_version: noticeVersion,
        notice_language: language,
      })
    ).json(),
};
