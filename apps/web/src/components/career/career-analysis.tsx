"use client";

import { useState } from "react";
import { useLocale } from "next-intl";
import { api, type Birth, type Chart, type Place } from "@/lib/api";
import { ResultExplainer } from "@/components/explanation/result-explainer";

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
  forecasts: { years: number; explanation: string; status: string; periods: { level: string; lord: string; start: string; end: string }[] }[];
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
  const [expandedPlanet, setExpandedPlanet] = useState<string | null>(null);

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
          <h2 className="text-xl font-semibold">{hi ? "आने वाले 5 और 10 साल: दशा समयरेखा" : "Your next 5 and 10 years: Dasha timeline"}</h2>
          <p className="mt-2 text-sm text-muted-foreground">{hi ? "यह गणना की गई विंशोत्तरी दशा-अवधियों की समयरेखा है, करियर की गारंटीकृत भविष्यवाणी नहीं।" : "This is a timeline of calculated Vimshottari periods, not a guaranteed career prediction."}</p>
          {report.forecasts.map(h => <div key={h.years} className="mt-4 rounded-xl bg-raised p-4">
            <h3 className="font-semibold">{hi ? "अगले" : "Next"} {h.years} {hi ? "वर्ष" : "years"}</h3>
            <p className="mt-1 text-sm text-muted-foreground">{hi ? "इन अवधियों का करियर अर्थ अभी विशेषज्ञ समीक्षा की प्रतीक्षा में है।" : h.explanation}</p>
            <ol className="mt-3 space-y-2">{h.periods.map((p, i) => <li key={p.level + p.lord + p.start + i} className="border-t border-line pt-2">
              <span className="font-medium capitalize">{p.lord} · {hi ? (p.level === "Mahadasha" ? "महादशा" : p.level === "Antardasha" ? "अंतर्दशा" : "प्रत्यंतर दशा") : p.level}</span>
              <p className="text-sm text-muted-foreground">{new Date(p.start).toLocaleDateString(hi ? "hi-IN" : "en-IN")} – {new Date(p.end).toLocaleDateString(hi ? "hi-IN" : "en-IN")}</p>
            </li>)}</ol>
          </div>)}
          <p className="mt-4 text-xs text-muted-foreground">{hi ? "दशा की तारीखें गणना हैं; व्यक्तिगत करियर निष्कर्ष अभी उपलब्ध नहीं हैं।" : "Dasha dates are calculated outputs; personalized career conclusions are not yet available."}</p>
        </div>
        <div className="rounded-2xl border border-line p-5">
          <p className="font-semibold">{hi ? "व्याख्या की स्थिति" : "Interpretation status"}</p>
          <p className="mt-2">{hi ? "विशेषज्ञ समीक्षा लंबित" : "Expert review pending"}</p>
          <p className="mt-2 text-sm text-muted-foreground">{report.interpretation_message}</p>
        </div>
        <div className="rounded-2xl border border-line bg-raised p-5">
          <h2 className="text-lg font-semibold">{hi ? "इस चार्ट को कैसे पढ़ें" : "How to read this chart"}</h2>
          <p className="mt-2 text-sm text-muted-foreground">{hi
            ? "यह तालिका ग्रहों की गणना की गई स्थिति दिखाती है। यह अपने आप में नौकरी, तरक्की या कमाई की भविष्यवाणी नहीं है। नीचे हर कॉलम का आसान अर्थ दिया है।"
            : "This table shows where the planets were placed according to the selected calculation method. It does not, by itself, predict a job, promotion or income. Here is what each column means."}</p>
          <dl className="mt-4 grid gap-3 sm:grid-cols-2">
            {[
              [hi ? "ग्रह" : "Planet", hi ? "सूर्य, चंद्रमा, मंगल जैसे खगोलीय पिंड। ज्योतिष में हर ग्रह को अलग प्रतीकात्मक अर्थ दिया जाता है।" : "The celestial bodies being mapped. Traditional Jyotish assigns each planet symbolic themes."],
              ["D1 — राशि कुंडली", hi ? "मुख्य जन्म कुंडली। इसमें ग्रहों की राशि और भाव में स्थिति दिखाई जाती है।" : "The main birth chart. It shows each planet's zodiac sign and house."],
              [hi ? "भाव (House)" : "House (Bhava)", hi ? "कुंडली के 12 हिस्सों में से एक। हर भाव जीवन के अलग क्षेत्र से जुड़ा माना जाता है।" : "One of the 12 sections of a chart. Each house is traditionally associated with an area of life."],
              ["D9 — नवांश", hi ? "D1 को और बारीकी से देखने वाला विभाजित चार्ट। इसकी व्याख्या के लिए अलग नियम चाहिए।" : "A divisional chart used to examine the birth chart in more detail. It requires its own interpretation rules."],
              ["D10 — दशांश", hi ? "कर्म और पेशे से जुड़े विषयों के पारंपरिक अध्ययन में इस्तेमाल होने वाला विभाजित चार्ट।" : "A divisional chart traditionally used when examining work and profession."],
              [hi ? "वक्री (Retrograde)" : "Retrograde", hi ? "पृथ्वी से देखने पर ग्रह पीछे चलता हुआ दिखाई देता है। ग्रह सचमुच उल्टी दिशा में नहीं घूमता।" : "The planet appears to move backward when viewed from Earth. It is an apparent motion, not a literal reversal."]
            ].map(([term, meaning]) => <div key={term}>
              <dt className="font-semibold">{term}</dt>
              <dd className="mt-1 text-sm text-muted-foreground">{meaning}</dd>
            </div>)}
          </dl>
          <p className="mt-4 border-t border-line pt-3 text-sm text-muted-foreground">{hi
            ? "ध्यान दें: ग्रहों के करियर-संबंधी अर्थ तभी दिखाए जाएँगे जब उनके नियमों की प्रामाणिक पुस्तकीय स्रोतों से पुष्टि और ज्योतिष विशेषज्ञ की समीक्षा हो जाएगी।"
            : "Please note: career-specific meanings will appear only after the underlying rules are supported by classical sources and reviewed by a Jyotish expert."}</p>
        </div>
        <div>
          <h2 className="mb-3 text-xl font-semibold">{hi ? "ग्रहों के गणितीय संकेत" : "Calculated planetary factors"}</h2>
          <div className="overflow-x-auto rounded-2xl border border-line">
            <table className="w-full min-w-[620px] text-sm">
              <thead className="bg-raised"><tr>
                {[hi ? "ग्रह" : "Planet", "D1", hi ? "भाव" : "House", "D9", "D10", hi ? "वक्री" : "Retrograde"].map(x => <th key={x} className="p-3 text-left font-semibold">{x}</th>)}
              </tr></thead>
              <tbody>{report.chart_observations.filter(x => x.key !== "ascendant").map(row => {
                const planetNotes: Record<string, [string, string]> = {
                  sun: ["Identity, confidence and authority are traditional symbolic themes associated with the Sun.", "सूर्य को परंपरागत रूप से आत्मविश्वास, पहचान और अधिकार जैसे विषयों का प्रतीक माना जाता है।"],
                  moon: ["The Moon is traditionally associated with emotions, habits and the mind.", "चंद्रमा को परंपरागत रूप से मन, भावनाओं और आदतों से जोड़ा जाता है।"],
                  mars: ["Mars is traditionally associated with energy, initiative and action.", "मंगल को परंपरागत रूप से ऊर्जा, पहल और कार्य करने की क्षमता से जोड़ा जाता है।"],
                  mercury: ["Mercury is traditionally associated with learning, communication and analysis.", "बुध को परंपरागत रूप से सीखने, संवाद और विश्लेषण से जोड़ा जाता है।"],
                  jupiter: ["Jupiter is traditionally associated with knowledge, teaching and guidance.", "गुरु को परंपरागत रूप से ज्ञान, शिक्षा और मार्गदर्शन से जोड़ा जाता है।"],
                  venus: ["Venus is traditionally associated with relationships, creativity and comforts.", "शुक्र को परंपरागत रूप से संबंधों, रचनात्मकता और सुख-सुविधाओं से जोड़ा जाता है।"],
                  saturn: ["Saturn is traditionally associated with discipline, responsibility and sustained effort.", "शनि को परंपरागत रूप से अनुशासन, जिम्मेदारी और निरंतर प्रयास से जोड़ा जाता है।"],
                  rahu: ["Rahu is a lunar node, not a physical planet. Traditional texts give it separate symbolic meanings.", "राहु चंद्रमा का एक गणितीय नोड है, भौतिक ग्रह नहीं। पारंपरिक ग्रंथ इसे अलग प्रतीकात्मक अर्थ देते हैं।"],
                  ketu: ["Ketu is the opposite lunar node, not a physical planet. Its interpretation depends on the full chart and tradition.", "केतु राहु के विपरीत स्थित चंद्र नोड है, भौतिक ग्रह नहीं। इसकी व्याख्या पूरी कुंडली और परंपरा पर निर्भर करती है।"]
                };
                const note = planetNotes[row.key] ?? [ "This is the calculated placement for this chart.", "यह इस कुंडली के लिए गणना की गई स्थिति है।" ];
                const signD1 = row.d1_sign == null ? null : (hi ? signsHi : signsEn)[row.d1_sign];
                const signD9 = row.d9_sign == null ? null : (hi ? signsHi : signsEn)[row.d9_sign];
                const signD10 = row.d10_sign == null ? null : (hi ? signsHi : signsEn)[row.d10_sign];
                const open = expandedPlanet === row.key;
                return <><tr key={row.key} className="border-t border-line">
                  <td className="p-3"><button type="button" aria-expanded={open} onClick={() => setExpandedPlanet(open ? null : row.key)} className="font-semibold underline-offset-4 hover:underline">{row.label} <span aria-hidden="true">{open ? "−" : "+"}</span><span className="sr-only">{hi ? "विवरण खोलें" : "Show explanation"}</span></button></td>
                  <td className="p-3">{signD1 ?? "—"}</td>
                  <td className="p-3">{row.d1_house ?? "—"}</td>
                  <td className="p-3">{signD9 ?? "—"}</td>
                  <td className="p-3">{signD10 ?? "—"}</td>
                  <td className="p-3">{row.retrograde == null ? "—" : row.retrograde ? (hi ? "हाँ" : "Yes") : (hi ? "नहीं" : "No")}</td>
                </tr>{open && <tr key={row.key + "-explain"} className="border-t border-line bg-raised"><td colSpan={6} className="p-4">
                  <p className="font-semibold">{hi ? "इस ग्रह का आसान अर्थ" : "In simple terms"}</p>
                  <p className="mt-1 text-sm">{hi ? note[1] : note[0]}</p>
                  <p className="mt-3 text-sm">{hi ? "आपकी गणना:" : "Your calculated placements:"} {hi ? "D1" : "D1"}: {signD1 ?? "—"} · {hi ? "भाव" : "House"}: {row.d1_house ?? "—"} · D9: {signD9 ?? "—"} · D10: {signD10 ?? "—"}.</p>
                  <p className="mt-2 text-sm text-muted-foreground">{hi
                    ? "यह ग्रह का पारंपरिक सामान्य प्रतीकात्मक अर्थ है, आपकी नौकरी या भविष्य का निष्कर्ष नहीं। इस स्थिति का करियर से संबंध तभी बताया जाएगा जब संबंधित नियमों की शास्त्रीय स्रोतों से पुष्टि और विशेषज्ञ समीक्षा हो।"
                    : "This is a general traditional symbolism, not a conclusion about your job or future. A career-specific reading will be shown only after the relevant rule is supported by classical sources and reviewed by an expert."}</p>
                </td></tr>}</>;
              })}</tbody>
            </table>
          </div>
        </div>
        <div>
          <h2 className="mb-2 text-xl font-semibold">{hi ? "विंशोत्तरी दशा" : "Vimshottari Dasha"}</h2>
          <p className="mb-3 text-sm text-muted-foreground">{hi
            ? "दशा वैदिक ज्योतिष की समय-चक्र पद्धति है। हर अवधि का नाम एक ग्रह पर होता है। तारीखें गणना से आती हैं; वे अपने आप में यह नहीं बतातीं कि उस समय करियर में क्या होगा।"
            : "Dasha is a traditional Jyotish timeline. Each period is named after a planet. These dates are calculated from the chart; they do not, on their own, tell you what will happen in your career."}</p>
          {report.chart.dasha ? <ul className="flex flex-col gap-2">{report.chart.dasha.periods.map((period, i) => <li key={i} className="rounded-xl border border-line p-3">
            <strong className="capitalize">{period.lord}</strong> · {new Date(period.start).toLocaleDateString(hi ? "hi-IN" : "en-IN")} – {new Date(period.end).toLocaleDateString(hi ? "hi-IN" : "en-IN")}<p className="mt-1 text-sm text-muted-foreground">{hi ? "इस ग्रह की दशा-अवधि। इसका करियर पर क्या अर्थ निकलेगा, यह सत्यापित नियमों और पूरी कुंडली पर निर्भर करेगा।" : "A period associated with this planet in the Dasha system. Any career interpretation depends on verified rules and the full chart."}</p>
          </li>)}</ul> : <p className="text-sm text-muted-foreground">{hi ? "जन्म समय उपलब्ध न होने के कारण सटीक दशा नहीं दिखाई जा सकती।" : "Exact Dasha is unavailable because a birth time was not provided."}</p>}
        </div>
        <ResultExplainer topic="career" />
        <div>
          <h2 className="mb-3 text-xl font-semibold">{hi ? "सीमाएँ और सावधानियाँ" : "Limitations and cautions"}</h2>
          <ul className="list-disc space-y-2 pl-5 text-sm text-muted-foreground">{report.limitations.map(item => <li key={item}>{item}</li>)}</ul>
        </div>
        <p className="text-xs text-muted-foreground">{hi ? "गणना संस्करण" : "Calculation versions"}: {report.chart.engine_version} · {report.chart.ephemeris_version} · {report.chart.convention_version}</p>
      </section>}
    </div>
  );
}
