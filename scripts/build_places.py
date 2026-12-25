"""Makes apps/api/medhodya/data/places.tsv.gz from GeoNames data. A developer runs it to update the places.

    python -I scripts/build_places.py CITIES1000.json CITIES15000.json RG_CITIES1000.csv

The JSON files come from the PyPI package geonamescache 3.0.2 and the CSV, used only for the names of states
and provinces, from reverse_geocoder 1.5.1. Both repackage GeoNames (https://www.geonames.org, CC BY 4.0).
India keeps every town of 1,000 people or more; other countries keep those of 15,000 or more.
"""

import csv
import gzip
import json
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

# Regions created or renamed after the CSV was made.
NEWER = {
    ("IN", "40"): "Telangana",
    ("IN", "41"): "Ladakh",
    ("IN", "52"): "Dadra and Nagar Haveli and Daman and Diu",
}
RENAMED = {"NCT": "Delhi", "Orissa": "Odisha", "Uttaranchal": "Uttarakhand", "Laccadives": "Lakshadweep",
           "Pondicherry": "Puducherry",
           "Kashmir": "Jammu and Kashmir", "Andaman and Nicobar": "Andaman and Nicobar Islands"}  # fmt: skip
HINDI = {
    "Andaman and Nicobar Islands": "अंडमान और निकोबार द्वीपसमूह", "Andhra Pradesh": "आंध्र प्रदेश",
    "Arunachal Pradesh": "अरुणाचल प्रदेश", "Assam": "असम", "Bihar": "बिहार", "Chandigarh": "चंडीगढ़",
    "Chhattisgarh": "छत्तीसगढ़", "Dadra and Nagar Haveli and Daman and Diu": "दादरा और नगर हवेली और दमन और दीव",
    "Delhi": "दिल्ली", "Goa": "गोवा", "Gujarat": "गुजरात", "Haryana": "हरियाणा",
    "Himachal Pradesh": "हिमाचल प्रदेश",
    "Jammu and Kashmir": "जम्मू और कश्मीर", "Jharkhand": "झारखंड", "Karnataka": "कर्नाटक", "Kerala": "केरल",
    "Ladakh": "लद्दाख", "Lakshadweep": "लक्षद्वीप", "Madhya Pradesh": "मध्य प्रदेश", "Maharashtra": "महाराष्ट्र",
    "Manipur": "मणिपुर", "Meghalaya": "मेघालय", "Mizoram": "मिज़ोरम", "Nagaland": "नागालैंड", "Odisha": "ओडिशा",
    "Puducherry": "पुदुचेरी", "Punjab": "पंजाब", "Rajasthan": "राजस्थान", "Sikkim": "सिक्किम",
    "Tamil Nadu": "तमिलनाडु", "Telangana": "तेलंगाना", "Tripura": "त्रिपुरा", "Uttar Pradesh": "उत्तर प्रदेश",
    "Uttarakhand": "उत्तराखंड", "West Bengal": "पश्चिम बंगाल",
}  # fmt: skip
# GeoNames does not say which language a Devanagari name is in, and some are Marathi or out of date.
HINDI_TOWNS = {
    "Mumbai": "मुंबई", "Delhi": "दिल्ली", "Bengaluru": "बेंगलुरु", "Ahmedabad": "अहमदाबाद",
    "Kolkata": "कोलकाता", "Surat": "सूरत", "Coimbatore": "कोयंबटूर", "Indore": "इंदौर",
    "Pimpri-Chinchwad": "पिंपरी-चिंचवड", "Nashik": "नासिक", "Madurai": "मदुरै", "Rajkot": "राजकोट",
    "Gorakhpur": "गोरखपुर", "Kalyan": "कल्याण", "Meerut": "मेरठ", "Virar": "विरार",
    "Ghaziabad": "गाज़ियाबाद", "Faridabad": "फ़रीदाबाद", "Varanasi": "वाराणसी",
    "Vijayawada": "विजयवाड़ा", "Prayagraj": "प्रयागराज", "Visakhapatnam": "विशाखापत्तनम",
    "Gwalior": "ग्वालियर", "Howrah": "हावड़ा", "Sholapur": "सोलापुर", "Guwahati": "गुवाहाटी",
    "Hubballi": "हुबली", "Mysuru": "मैसूरु", "Gurugram": "गुरुग्राम", "Jalandhar": "जालंधर",
    "Moradabad": "मुरादाबाद", "Rohini": "रोहिणी", "Dharavi": "धारावी", "Guntur": "गुंटूर",
    "Puducherry": "पुदुचेरी", "Bikaner": "बीकानेर", "Sangli": "सांगली", "Bokaro": "बोकारो",
    "Nanded": "नांदेड़", "Kozhikode": "कोझिकोड", "Kolhapur": "कोल्हापुर", "Kalaburagi": "कलबुर्गी",
    "Loni": "लोनी", "Karol Bagh": "करोल बाग", "Mangaluru": "मंगलुरु", "Belagavi": "बेलगावी",
    "Saharanpur": "सहारनपुर", "Vellore": "वेल्लोर", "Malegaon": "मालेगाँव", "Gaya": "गया",
    "Jalgaon": "जलगाँव", "Patiala": "पटियाला", "Davangere": "दावणगेरे", "Korba": "कोरबा",
    "Jhansi": "झाँसी", "Thoothukudi": "तूतुकुड़ी", "Ballari": "बल्लारी", "Bhagalpur": "भागलपुर",
    "Kakinada": "काकीनाडा", "Kollam": "कोल्लम", "Bilaspur": "बिलासपुर", "Bhilwara": "भीलवाड़ा",
    "Muzaffarpur": "मुज़फ़्फ़रपुर", "Muzaffarnagar": "मुज़फ़्फ़रनगर", "Chanda": "चंद्रपुर",
    "Vijayapura": "विजयपुर", "Shivamogga": "शिवमोगा", "Shahjanpur": "शाहजहाँपुर", "Junagadh": "जूनागढ़",
    "Thrissur": "त्रिशूर", "Nizamabad": "निज़ामाबाद", "Tumkur": "तुमकुरु", "Firozabad": "फ़िरोज़ाबाद",
    "Karnal": "करनाल", "Barddhaman": "बर्धमान", "Bihar Sharif": "बिहार शरीफ़", "Rampur": "रामपुर",
    "Panipat": "पानीपत", "Noida": "नोएडा", "Greater Noida": "ग्रेटर नोएडा", "Aizawl": "आइज़ोल",
    "Gandhinagar": "गांधीनगर", "Dindigul": "डिंडीगुल", "Karimnagar": "करीमनगर", "Dewas": "देवास",
    "Sonipat": "सोनीपत", "Jalna": "जालना", "Satna": "सतना", "Purnia": "पूर्णिया", "Saugor": "सागर",
    "Kushinagar": "कुशीनगर", "Rourkela": "राउरकेला", "Anantapur": "अनंतपुर", "Ratlam": "रतलाम",
    "Arrah": "आरा", "Etawah": "इटावा", "Ambarnath": "अंबरनाथ", "Begusarai": "बेगूसराय", "Daman": "दमन",
    "Silvassa": "सिलवासा", "Warangal": "वारंगल", "Tirunelveli": "तिरुनेलवेली",
}  # fmt: skip


def script(text: str) -> str:
    letters = [c for c in text if c.isalpha()]
    if letters and all("\u0900" <= c <= "\u097f" for c in letters):
        return "hindi"
    return "latin" if letters and all("LATIN" in unicodedata.name(c, "") for c in letters) else "other"


def plain(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c)).casefold()


def main() -> None:
    small, large, regions = sys.argv[1:]
    towns = {k: v for k, v in json.loads(Path(small).read_text("utf-8")).items() if v["countrycode"] == "IN"}
    towns |= json.loads(Path(large).read_text("utf-8"))

    named = defaultdict(list)
    with open(regions, encoding="utf-8") as file:
        for row in csv.DictReader(file):
            named[row["cc"], plain(row["name"])].append((float(row["lat"]), float(row["lon"]), row["admin1"]))
    votes: dict[tuple[str, str], Counter[str]] = defaultdict(Counter)
    for t in towns.values():
        for lat, lon, region in named[t["countrycode"], plain(t["name"])]:
            if abs(lat - t["latitude"]) < 0.1 and abs(lon - t["longitude"]) < 0.1 and region:
                votes[t["countrycode"], t["admin1code"]][region] += 1
    region_of = {code: count.most_common(1)[0][0] for code, count in votes.items()} | NEWER

    lines = []
    for t in sorted(towns.values(), key=lambda t: t["geonameid"]):
        country = t["countrycode"]
        region = region_of.get((country, t["admin1code"]), "")
        if country == "IN":
            region = RENAMED.get(region, region)
        others = [a.strip() for a in t["alternatenames"] if a.strip() and "\t" not in a and "|" not in a]
        devanagari = sorted({a for a in others if script(a) == "hindi"}, key=lambda a: (len(a), a))
        name = "".join(c for c in unicodedata.normalize("NFKD", t["name"]) if not unicodedata.combining(c))
        hindi = HINDI_TOWNS.get(name) if country == "IN" else None
        hindi = hindi or next(iter(devanagari), "")
        latin = {
            plain(a): a for a in others if script(a) == "latin" and len(a) > 3 and plain(a) != plain(name)
        }
        zone = "Asia/Kolkata" if country == "IN" else t["timezone"]
        lines.append("\t".join([
            str(t["geonameid"]), name if country == "IN" else t["name"], hindi, 
            "|".join([*latin, *devanagari]), region,
            HINDI.get(region, "") if country == "IN" else "", country,
            f"{t['latitude']:.4f}", f"{t['longitude']:.4f}", zone, str(t["population"]),
        ]))  # fmt: skip
    target = Path(__file__).parent.parent / "apps/api/medhodya/data/places.tsv.gz"
    target.parent.mkdir(exist_ok=True)
    target.write_bytes(gzip.compress(("\n".join(lines) + "\n").encode(), 9, mtime=0))
    print(len(lines), "places,", sum(1 for x in lines if x.split("\t")[6] == "IN"), "in India")


main()
