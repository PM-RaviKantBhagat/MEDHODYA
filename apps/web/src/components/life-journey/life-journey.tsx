"use client";

import { useState } from "react";
import { useLocale } from "next-intl";
import { api, type Birth, type LifeJourney, type Place } from "@/lib/api";

export function LifeJourneyView() {
  const locale = useLocale();
  const hi = locale === "hi";
  const [name, setName] = useState("");
  const [birthDate, setBirthDate] = useState("");
  const [birthTime, setBirthTime] = useState("12:00");
  const [accuracy, setAccuracy] = useState<Birth["accuracy"]>("exact");
  const [uncertainty, setUncertainty] = useState("15");
  const [placeQuery, setPlaceQuery] = useState("");
  const [places, setPlaces] = useState<Place[]>([]);
  const [place, setPlace] = useState<Place | null>(null);
  const [report, setReport] = useState<LifeJourney | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function searchPlaces(value: string) {
    setPlaceQuery(value); setPlace(null);
    if (value.trim().length < 2) { setPlaces([]); return; }
    try { setPlaces(await api.places(value.trim())); } catch { setPlaces([]); }
  }

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!place || !birthDate || accuracy === "unknown") return;
    setBusy(true); setError(""); setReport(null);
    const birth: Birth = {
      birth_date: birthDate, local_time: birthTime, accuracy,
      uncertainty_minutes: accuracy === "approximate" ? Number(uncertainty) : null,
      fold: null, latitude: place.latitude, longitude: place.longitude, timezone: place.timezone,
    };
    try { setReport(await api.lifeJourney(birth)); }
    catch (e) { setError(e instanceof Error ? e.message : (hi ? "रिपोर्ट नहीं बन सकी।" : "The report could not be generated.")); }
    finally { setBusy(false); }
  }

  const labels: Record<string, string> = hi
    ? { personal: "व्यक्तिगत जीवन", family: "परिवार", career: "करियर" }
    : { personal: "Personal life", family: "Family", career: "Career" };
  const timelineLabels: Record<string, string> = hi
    ? { past: "पिछले 15 साल", "1": "अगला 1 साल", "5": "अगले 5 साल", "10": "अगले 10 साल" }
    : { past: "The past 15 years", "1": "The next year", "5": "The next 5 years", "10": "The next 10 years" };

  return <div className="flex flex-col gap-8">
    <p className="text-lg text-muted-foreground">{hi
      ? "अपने जीवन की पिछली और आने वाली समयरेखा देखें। अभी यह रिपोर्ट ग्रह-अवधियों की गणना दिखाती है; व्यक्तिगत ज्योतिषीय निष्कर्ष विशेषज्ञ समीक्षा के बाद ही जोड़े जाएँगे।"
      : "Explore a timeline of past and upcoming planetary periods. This release shows calculated timing; personalized Jyotish interpretations will be added only after expert review."}</p>
    <form onSubmit={submit} className="flex flex-col gap-5 rounded-2xl border border-line bg-raised p-5">
      <label className="flex flex-col gap-2"><span>{hi ? "आपका नाम" : "Your name"}</span>
        <input required value={name} onChange={e => setName(e.target.value)} maxLength={80} autoComplete="name" className="rounded-xl border border-line bg-background p-3" />
      </label>
      <label className="flex flex-col gap-2"><span>{hi ? "जन्म तारीख" : "Date of birth"}</span>
        <input required type="date" value={birthDate} onChange={e => setBirthDate(e.target.value)} className="rounded-xl border border-line bg-background p-3" />
      </label>
      <label className="flex flex-col gap-2"><span>{hi ? "जन्म का समय" : "Time of birth"}</span>
        <input required type="time" value={birthTime} onChange={e => setBirthTime(e.target.value)} className="rounded-xl border border-line bg-background p-3" />
      </label>
      <label className="flex flex-col gap-2"><span>{hi ? "समय की सटीकता" : "Birth-time accuracy"}</span>
        <select value={accuracy} onChange={e => setAccuracy(e.target.value as Birth["accuracy"])} className="rounded-xl border border-line bg-background p-3">
          <option value="exact">{hi ? "सटीक" : "Exact"}</option><option value="approximate">{hi ? "लगभग" : "Approximate"}</option><option value="unknown">{hi ? "पता नहीं" : "Unknown"}</option>
        </select>
      </label>
      {accuracy === "approximate" && <label className="flex flex-col gap-2"><span>{hi ? "संभावित अंतर (मिनट)" : "Possible time uncertainty (minutes)"}</span>
        <input type="number" min="1" max="120" value={uncertainty} onChange={e => setUncertainty(e.target.value)} className="rounded-xl border border-line bg-background p-3" />
      </label>}
      <label className="flex flex-col gap-2"><span>{hi ? "जन्म स्थान" : "Place of birth"}</span>
        <input required value={placeQuery} onChange={e => void searchPlaces(e.target.value)} placeholder={hi ? "शहर या कस्बा खोजें" : "Search city or town"} className="rounded-xl border border-line bg-background p-3" />
      </label>
      {places.length > 0 && <div className="flex flex-col rounded-xl border border-line">{places.map(item => <button type="button" key={item.id} onClick={() => { setPlace(item); setPlaceQuery([item.name,item.region,item.country].filter(Boolean).join(", ")); setPlaces([]); }} className="border-b border-line p-3 text-left last:border-0 hover:bg-raised">{hi ? item.name_hi || item.name : item.name}{item.region ? ", "+item.region : ""}, {item.country}</button>)}</div>}
      {place && <p className="text-sm text-muted-foreground">{hi ? "चुना गया स्थान:" : "Selected place:"} {placeQuery}</p>}
      {accuracy === "unknown" && <p className="text-sm text-amber-700">{hi ? "Navamsha दशा समयरेखा के लिए जन्म समय आवश्यक है। समय ज्ञात न हो तो अभी रिपोर्ट नहीं बनाई जा सकती।" : "A birth time is required for Navamsha Dasha timelines. We won't invent one if it is unknown."}</p>}
      {error && <p role="alert" className="text-sm text-red-700">{error}</p>}
      <button disabled={busy || !place || !birthDate || !name.trim() || accuracy === "unknown"} className="rounded-full bg-foreground px-6 py-3 font-semibold text-background disabled:opacity-50">{busy ? (hi ? "रिपोर्ट बनाई जा रही है…" : "Building your report…") : (hi ? "मेरी जीवन यात्रा बनाएँ" : "Build my Life Journey")}</button>
      <p className="text-xs text-muted-foreground">{hi ? "नाम केवल रिपोर्ट में संबोधन के लिए है। गणना के लिए जन्म विवरण Navamsha API को सुरक्षित सर्वर अनुरोध में भेजे जाते हैं।" : "Your name is used only to address the report. Birth details are sent to Navamsha through a server-side request for calculations."}</p>
    </form>

    {report && <section aria-live="polite" className="flex flex-col gap-6">
      <div className="rounded-2xl border border-line p-5">
        <p className="text-sm text-muted-foreground">{hi ? "आपकी जीवन यात्रा" : "YOUR LIFE JOURNEY"}</p>
        <h2 className="mt-1 text-2xl font-semibold">{hi ? name + " जी" : name}</h2>
        <p className="mt-2 text-sm text-muted-foreground">{report.provider} · {report.report_version} · {new Date(report.generated_at).toLocaleString(hi ? "hi-IN" : "en-IN")}</p>
        <p className="mt-3 text-sm">{hi ? "समीक्षा स्थिति: विशेषज्ञ अनुमोदन लंबित" : "Review status: awaiting Jyotish expert approval"}</p>
      </div>
      <div className="rounded-2xl border border-line p-5">
        <h2 className="text-xl font-semibold">{hi ? "जीवन के क्षेत्र" : "Life categories"}</h2>
        <div className="mt-3 grid gap-3 md:grid-cols-3">{report.categories.map(category => <div key={category.category} className="rounded-xl bg-raised p-4">
          <p className="font-semibold">{labels[category.category] ?? category.category}</p>
          <p className="mt-2 text-sm text-muted-foreground">{hi ? "व्यक्तिगत व्याख्या विशेषज्ञ समीक्षा के बाद उपलब्ध होगी।" : category.message}</p>
          <p className="mt-2 text-xs">{hi ? "समीक्षा लंबित" : "Expert review pending"}</p>
        </div>)}</div>
      </div>
      <div className="flex flex-col gap-4">
        <h2 className="text-xl font-semibold">{hi ? "समयरेखा" : "Your timelines"}</h2>
        {report.timelines.map(timeline => <div key={timeline.direction + timeline.years} className="rounded-2xl border border-line p-5">
          <h3 className="text-lg font-semibold">{timelineLabels[timeline.direction === "past" ? "past" : String(timeline.years)]}</h3>
          <p className="mt-1 text-sm text-muted-foreground">{new Date(timeline.start).toLocaleDateString(hi ? "hi-IN" : "en-IN")} – {new Date(timeline.end).toLocaleDateString(hi ? "hi-IN" : "en-IN")}</p>
          {timeline.periods.length === 0 ? <p className="mt-3 text-sm text-muted-foreground">{hi ? "इस अवधि के लिए कोई दशा अवधि उपलब्ध नहीं है।" : "No Dasha periods were returned for this time window."}</p> :
            <ol className="mt-4 space-y-3">{timeline.periods.map((period, index) => <li key={period.lord + period.start + index} className="border-t border-line pt-3">
              <p className="font-medium">{period.lord} · {hi ? "महादशा" : period.level}</p>
              <p className="text-sm text-muted-foreground">{new Date(period.start).toLocaleDateString(hi ? "hi-IN" : "en-IN")} – {new Date(period.end).toLocaleDateString(hi ? "hi-IN" : "en-IN")}</p>
            </li>)}</ol>}
          <p className="mt-3 text-xs text-muted-foreground">{hi ? "यह ग्रह-अवधियों की गणना है, घटनाओं का दावा नहीं।" : "These are calculated planetary periods, not claims that particular events occurred."}</p>
        </div>)}
      </div>
      <div className="rounded-2xl border border-line p-5">
        <h2 className="text-xl font-semibold">{hi ? "गणना का आधार और स्रोत" : "Calculation evidence and sources"}</h2>
        <p className="mt-2 text-sm text-muted-foreground">{hi ? "API संदर्भ गणना का स्रोत बताते हैं, शास्त्रीय भविष्यवाणी के प्रमाण नहीं। शास्त्रीय नियमों के संदर्भ अनुमोदन के बाद यहाँ जोड़े जाएँगे।" : "API references identify calculation provenance, not classical predictive evidence. Classical rule citations will be added after review."}</p>
        <ul className="mt-3 space-y-3">{report.evidence.map((item, index) => <li key={index} className="border-t border-line pt-3"><p className="font-medium">{item.source} · {item.reference}</p><p className="mt-1 text-sm text-muted-foreground">{item.detail}</p></li>)}</ul>
        <p className="mt-4 text-xs text-muted-foreground">{hi ? "नियम संस्करण: अभी कोई व्यक्तिगत भविष्यवाणी नियम अनुमोदित नहीं है।" : "Rule version: no personalized prediction rules are approved yet."}</p>
      </div>
      <div className="rounded-2xl border border-line p-5">
        <h2 className="font-semibold">{hi ? "महत्वपूर्ण सीमाएँ" : "Important limitations"}</h2>
        <ul className="mt-2 list-disc space-y-2 pl-5 text-sm text-muted-foreground">{report.limitations.map((item,index) => <li key={index}>{item}</li>)}</ul>
      </div>
    </section>}
  </div>;
}
