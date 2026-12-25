"use client";

import { useState } from "react";
import { useLocale } from "next-intl";
import { api, type Birth, type Chart, type Place } from "@/lib/api";

type Report = {
  report_version: string;
  generated_at: string;
  chart: Chart;
  chart_observations: {
    key: string;
    label: string;
    d1_sign?: number | null;
    d1_house?: number | null;
    d9_sign?: number | null;
    d10_sign?: number | null;
    retrograde?: boolean | null;
    time_sensitive?: boolean;
    varies?: Record<string, number[]>;
  }[];
  interpretation_status: string;
  interpretation_message: string;
  limitations: string[];
};

const signsEn = ["Aries","Taurus","Gemini","Cancer","Leo","Virgo","Libra","Scorpio","Sagittarius","Capricorn","Aquarius","Pisces"];
const signsHi = ["मेष","वृषभ","मिथुन","कर्क","सिंह","कन्या","तुला","वृश्चिक","धनु","मकर","कुंभ","मीन"];

export function CareerAnalysis() {
  const locale = useLocale();
  const hi = locale === "hi";
  const [birthDate, setBirthDate] = useState("");
  const [birthTime, setBirthTime] = useState("12:00");
  const [accuracy, setAccuracy] = useState<Birth["accuracy"]>("exact");
  const [uncertainty, setUncertainty] = useState("15");
  const [placeQuery, setPlaceQuery] = useState("");
  const [places, setPlaces] = useState<Place[]>([]);
  const [place, setPlace] = useState<Place | null>(null);
  const [report, setReport] = useState<Report | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function searchPlaces(value: string) {
    setPlaceQuery(value);
    setPlace(null);
    if (value.trim().length < 2) { setPlaces([]); return; }
    try { setPlaces(await api.places(value.trim())); } catch { setPlaces([]); }
  }

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!place || !birthDate) return;
    setBusy(true); setError(""); setReport(null);
    const birth: Birth = {
      birth_date: birthDate,
      local_time: accuracy === "unknown" ? null : birthTime,
      accuracy,
      uncertainty_minutes: accuracy === "approximate" ? Number(uncertainty) : null,
      fold: null,
      latitude: place.latitude,
      longitude: place.longitude,
      timezone: place.timezone,
    };
    try { setReport(await api.career(birth) as Report); }
    catch (e) { setError(e instanceof Error ? e.message : (hi ? "रिपोर्ट नहीं बन सकी।" : "The report could not be generated.")); }
    finally { setBusy(false); }
  }

  return (
    <div className="flex flex-col gap-8">
      <p className="text-lg text-muted-foreground">
        {hi
          ? "जन्म विवरण से D1, D10 और विंशोत्तरी दशा के गणितीय संकेत देखें। अभी पारंपरिक करियर व्याख्याएँ विशेषज्ञ समीक्षा की प्रतीक्षा में हैं।"
          : "Explore calculated D1, D10 and Vimshottari Dasha factors from your birth details. Traditional career interpretations are awaiting expert review."}
      </p>
      <form onSubmit={submit} className="flex flex-col gap-5 rounded-2xl border border-line bg-raised p-5">
        <label className="flex flex-col gap-2">
          <span>{hi ? "जन्म तारीख" : "Date of birth"}</span>
          <input required type="date" value={birthDate} onChange={e => setBirthDate(e.target.value)} className="rounded-xl border border-line bg-background p-3" />
        </label>
        <label className="flex flex-col gap-2">
          <span>{hi ? "जन्म का समय" : "Birth time"}</span>
          <input type="time" value={birthTime} disabled={accuracy === "unknown"} onChange={e => setBirthTime(e.target.value)} className="rounded-xl border border-line bg-background p-3 disabled:opacity-50" />
        </label>
        <label className="flex flex-col gap-2">
          <span>{hi ? "समय की सटीकता" : "Birth-time accuracy"}</span>
          <select value={accuracy} onChange={e => setAccuracy(e.target.value as Birth["accuracy"])} className="rounded-xl border border-line bg-background p-3">
            <option value="exact">{hi ? "सटीक" : "Exact"}</option>
            <option value="approximate">{hi ? "लगभग" : "Approximate"}</option>
            <option value="unknown">{hi ? "पता नहीं" : "Unknown"}</option>
          </select>
        </label>
        {accuracy === "approximate" && <label className="flex flex-col gap-2">
          <span>{hi ? "समय में संभावित अंतर (मिनट)" : "Possible time uncertainty (minutes)"}</span>
          <input type="number" min="1" max="120" value={uncertainty} onChange={e => setUncertainty(e.target.value)} className="rounded-xl border border-line bg-background p-3" />
        </label>}
        <label className="flex flex-col gap-2">
          <span>{hi ? "जन्म स्थान खोजें" : "Search birth place"}</span>
          <input value={placeQuery} onChange={e => void searchPlaces(e.target.value)} placeholder={hi ? "शहर या कस्बा" : "City or town"} className="rounded-xl border border-line bg-background p-3" />
        </label>
        {places.length > 0 && <div className="flex flex-col rounded-xl border border-line">
          {places.map(item => <button type="button" key={item.id} onClick={() => { setPlace(item); setPlaceQuery([item.name, item.region, item.country].filter(Boolean).join(", ")); setPlaces([]); }} className="border-b border-line p-3 text-left last:border-0 hover:bg-raised">
            {hi ? item.name_hi || item.name : item.name}{item.region ? `, ${item.region}` : ""}, {item.country}
          </button>)}
        </div>}
        {place && <p className="text-sm text-muted-foreground">{hi ? "चुना गया स्थान:" : "Selected place:"} {placeQuery}</p>}
        {error && <p role="alert" className="text-sm text-red-700">{error}</p>}
        <button disabled={busy || !place || !birthDate} className="rounded-full bg-foreground px-6 py-3 font-semibold text-background disabled:opacity-50">
          {busy ? (hi ? "गणना हो रही है…" : "Calculating…") : (hi ? "करियर चार्ट देखें" : "Generate career chart")}
        </button>
      </form>
      {report && <section aria-live="polite" className="flex flex-col gap-6">
        <div className="rounded-2xl border border-line p-5">
          <p className="font-semibold">{hi ? "व्याख्या की स्थिति" : "Interpretation status"}</p>
          <p className="mt-2">{hi ? "विशेषज्ञ समीक्षा लंबित" : "Expert review pending"}</p>
          <p className="mt-2 text-sm text-muted-foreground">{report.interpretation_message}</p>
        </div>
        <div>
          <h2 className="mb-3 text-xl font-semibold">{hi ? "ग्रहों के गणितीय संकेत" : "Calculated planetary factors"}</h2>
          <div className="overflow-x-auto rounded-2xl border border-line">
            <table className="w-full min-w-[620px] text-sm">
              <thead className="bg-raised"><tr>
                {[hi ? "ग्रह" : "Planet", "D1", hi ? "भाव" : "House", "D9", "D10", hi ? "वक्री" : "Retrograde"].map(x => <th key={x} className="p-3 text-left font-semibold">{x}</th>)}
              </tr></thead>
              <tbody>{report.chart_observations.filter(x => x.key !== "ascendant").map(row => <tr key={row.key} className="border-t border-line">
                <td className="p-3">{row.label}</td>
                <td className="p-3">{row.d1_sign == null ? "—" : (hi ? signsHi : signsEn)[row.d1_sign]}</td>
                <td className="p-3">{row.d1_house ?? "—"}</td>
                <td className="p-3">{row.d9_sign == null ? "—" : (hi ? signsHi : signsEn)[row.d9_sign]}</td>
                <td className="p-3">{row.d10_sign == null ? "—" : (hi ? signsHi : signsEn)[row.d10_sign]}</td>
                <td className="p-3">{row.retrograde == null ? "—" : row.retrograde ? (hi ? "हाँ" : "Yes") : (hi ? "नहीं" : "No")}</td>
              </tr>)}</tbody>
            </table>
          </div>
        </div>
        <div>
          <h2 className="mb-3 text-xl font-semibold">{hi ? "विंशोत्तरी दशा" : "Vimshottari Dasha"}</h2>
          {report.chart.dasha ? <ul className="flex flex-col gap-2">{report.chart.dasha.periods.map((period, i) => <li key={i} className="rounded-xl border border-line p-3">
            <strong>{period.lord}</strong> · {new Date(period.start).toLocaleDateString(hi ? "hi-IN" : "en-IN")} – {new Date(period.end).toLocaleDateString(hi ? "hi-IN" : "en-IN")}
          </li>)}</ul> : <p className="text-sm text-muted-foreground">{hi ? "जन्म समय उपलब्ध न होने के कारण सटीक दशा नहीं दिखाई जा सकती।" : "Exact Dasha is unavailable because a birth time was not provided."}</p>}
        </div>
        <div>
          <h2 className="mb-3 text-xl font-semibold">{hi ? "सीमाएँ और सावधानियाँ" : "Limitations and cautions"}</h2>
          <ul className="list-disc space-y-2 pl-5 text-sm text-muted-foreground">{report.limitations.map(item => <li key={item}>{item}</li>)}</ul>
        </div>
        <p className="text-xs text-muted-foreground">{hi ? "गणना संस्करण" : "Calculation versions"}: {report.chart.engine_version} · {report.chart.ephemeris_version} · {report.chart.convention_version}</p>
      </section>}
    </div>
  );
}
