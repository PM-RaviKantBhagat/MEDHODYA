"use client";

import { useLocale } from "next-intl";

type Topic = "kundli" | "career" | "marriage" | "panchang" | "muhurat";

const copy: Record<Topic, { title: string; intro: string; sections: [string, string][]; note: string }> = {
  kundli: {
    title: "Understand your birth chart",
    intro: "A birth chart is a map of the sky for the date, time and place you entered. The chart is a set of calculated positions. Its traditional meaning comes from interpreting several factors together—not from reading one number in isolation.",
    sections: [
      ["Start with the Ascendant (Lagna)", "The Ascendant is the zodiac sign rising on the eastern horizon at the recorded birth time and place. In Jyotish it is used as the starting point for counting the twelve houses. If the birth time is missing or uncertain, the Ascendant and house positions may change, so house-based conclusions must be treated carefully."],
      ["Planets and zodiac signs", "A planet tells you which Jyotish graha is being considered; its sign tells you the zodiac area it occupied. A sign does not act like a simple label of good or bad. Traditional interpretation considers the planet's role, sign, house, dignity, relationships and the rest of the chart."],
      ["The twelve houses", "Houses are twelve life areas counted from the Ascendant under the selected house convention. A house number is a location in the chart, not a score. The meaning of a house is considered alongside its ruler, planets placed there and relevant aspects."],
      ["Nakshatra and Pada", "The zodiac is also divided into 27 Nakshatras, with each divided into four Padas. These are finer lunar-position divisions used in several Jyotish methods, including the starting point of Vimshottari Dasha. A Nakshatra name alone is not a complete personality or life prediction."],
      ["D1, D9 and D10", "D1 is the main birth chart. D9 (Navamsha) and D10 (Dashamsha) are divisional charts calculated by subdividing zodiac signs. They are not separate births or independent guarantees. Their use depends on the question and on specific interpretive rules."],
      ["How to read the whole picture", "A careful reading checks whether multiple relevant factors point in a similar direction, whether other factors modify them, and whether the birth time is reliable enough. One placement should never be used on its own to make a definite claim about a person's life."]
    ],
    note: "The positions and divisions shown here are calculations under the displayed conventions. Traditional meanings are interpretive, vary across Jyotish lineages and are not scientifically established predictions. A source-backed interpretation will identify its text and review status."
  },
  career: {
    title: "Understand your career chart",
    intro: "Career analysis in Parashari Jyotish is not based on one planet or one house. A responsible reading examines relevant houses in D1, the D10 chart, planetary condition and Dasha periods together. The calculations shown here are evidence for a reading, not a career verdict.",
    sections: [
      ["The 10th house: work and public contribution", "The 10th house is traditionally examined for profession, responsibilities, action and public standing. Its sign, ruler, occupants and connections are considered together. The house number alone does not tell you which job you should take or whether you will be promoted."],
      ["The 2nd, 6th and 11th houses", "In career-oriented readings, the 2nd is often examined for resources and accumulated income, the 6th for service, duties and competition, and the 11th for gains and networks. These are traditional associations. Their relevance must be established through a documented rule and the complete chart."],
      ["D10: the Dashamsha chart", "D10 is a divisional chart traditionally used to examine profession and work-related themes in greater detail. Small differences in birth time can change divisional placements. If the recorded time is approximate, the report must show which D10 factors may vary."],
      ["Planetary influences", "Sun, Saturn, Mercury, Jupiter and other planets may be considered under specific career rules. Their meaning depends on house rulership, placement, strength, relationships and the chart as a whole. A generic planet description is not a personalized career conclusion."],
      ["Vimshottari Dasha: timing periods", "Dasha is a traditional planetary-period system calculated from the Moon's Nakshatra. Mahadasha and Antardasha identify larger and smaller periods. Dates are calculated astronomical/astrological outputs; saying what a period means for someone's career requires a separate, cited and reviewed rule."],
      ["What a useful conclusion looks like", "A careful report explains the factors that support an interpretation, the factors that complicate it, the time window being discussed and the uncertainty. It should never promise a job, promotion, salary, business success or exact event date, and it should never choose a career for you."]
    ],
    note: "This is a traditional Jyotish framework, not a scientifically validated way to predict employment outcomes. This page quotes one book chapter, with its source. It is a traditional statement that fits the chart by calculation, not a promise about your work."
  },
  marriage: {
    title: "Understand the compatibility result",
    intro: "Ashtakoota matching compares selected birth-chart factors, especially the Moon's Nakshatra and Rashi, through eight traditional categories called Kootas. The total is one traditional matching aid—not a measure of love, character, safety or the future of a relationship.",
    sections: [
      ["What the score represents", "Each Koota has a defined maximum number of points. The result shows how the two entered charts compare under that specific scoring method. A higher total does not guarantee a happy marriage, and a lower total does not prove that a relationship will fail."],
      ["Why the eight Kootas are separate", "Each Koota checks a different traditional matching consideration. Read each category on its own: what was compared, how many points were available, how many were assigned and why. A single total can hide important differences between categories."],
      ["Exceptions and differing traditions", "Some rules have exceptions or are treated differently across texts and regional practices. When the result shows an exception or a range, it should be explained rather than silently reduced to one definitive number."],
      ["What this calculation cannot decide", "This score cannot assess communication, mutual respect, consent, shared goals, emotional safety, financial expectations or how two people treat one another. Those real-world factors matter deeply and should be discussed directly."]
    ],
    note: "This is a traditional compatibility framework, not a scientifically validated relationship test. It should support reflection and conversation, never pressure, stigma or a decision made on behalf of either person."
  },
  panchang: {
    title: "Understand today's Panchang",
    intro: "Panchang means a five-part almanac. It describes traditional calendar factors for a particular date and location. The timings can change by place because sunrise, sunset and the apparent positions of the Sun and Moon depend on location and time zone.",
    sections: [
      ["Tithi", "Tithi is a lunar day based on the angular distance between the Sun and Moon. It is not always the same as a civil calendar date and can begin or end during the day. The result shows the interval in which that Tithi applies."],
      ["Vara (weekday)", "Vara is the weekday in the local calendar. It is the familiar seven-day cycle, given traditional planetary associations in Jyotish and Hindu calendrical practice."],
      ["Nakshatra", "The Moon's position is mapped to one of 27 Nakshatras. A Nakshatra can change during a civil day, so the report may show more than one interval and the time when the change occurs."],
      ["Yoga and Karana", "Yoga is calculated from the combined longitudes of the Sun and Moon. Karana is half of a Tithi. Both are calendar limbs with traditional names and uses; neither should be treated as a standalone guarantee of an outcome."],
      ["Sunrise, sunset and inauspicious intervals", "Rahu Kaal, Yamaganda and Gulika are traditional time intervals derived from the local daylight period. Their clock times therefore differ by location and date. They are presented as traditional calendar guidance, not as scientifically demonstrated danger periods."],
      ["Why location and convention matter", "The selected place determines the local horizon and time zone used for the day's timings. Calendar traditions can differ in month naming and some conventions; the method and version shown with the result tell you which calculation was used."]
    ],
    note: "Panchang values are calculated for the selected place and date. Traditional interpretations are cultural and religious guidance; they are not scientific claims about whether an event will succeed or fail."
  },
  muhurat: {
    title: "Understand the suggested Muhurat",
    intro: "A Muhurat is a time window selected using traditional calendar rules for a particular activity. MEDHODYA searches the dates and intervals using the selected place, occasion and rule set. A suggested time is a result of those rules—not a guarantee of success.",
    sections: [
      ["Why the occasion matters", "Different activities can use different traditional criteria. The rules used for a wedding, house entry, travel or another occasion should not be assumed to be interchangeable."],
      ["Tithi and Nakshatra in each result", "The listed Tithi and Nakshatra show which lunar-calendar intervals overlap the suggested time. They help explain the calendar context of that window."],
      ["Why a result has a start and end", "A Muhurat is a time interval, not just a date. The window is bounded by the applicable calculation rules and can cross a local calendar boundary. Always read the date and local clock time together."],
      ["Cautions and unavailable dates", "A caution identifies a condition the current rules flag for attention. A date omitted from the results may have failed one or more filters; it does not mean the entire day is bad for every activity."],
      ["Local time and final checks", "The selected city affects sunrise-based calculations and the displayed local time. Before making an important commitment, verify practical details and consult a trusted practitioner if your family follows additional traditions."]
    ],
    note: "Muhurat selection follows a documented traditional rule set. It does not predict or guarantee the outcome of an event. The result should make its method, rules version and cautions visible."
  }
};

export function ResultExplainer({ topic }: { topic: Topic }) {
  const hi = useLocale() === "hi";
  const item = copy[topic];
  return (
    <section className="notice max-w-[58rem] px-5 py-6 sm:px-7" aria-labelledby={`explain-${topic}`}>
      <p className="text-sm font-semibold uppercase tracking-wide text-soft">{hi ? "आसान भाषा में समझें" : "Plain-language guide"}</p>
      <h2 id={`explain-${topic}`} className="mt-2 text-2xl font-bold">{hi ? ({
        kundli: "अपनी जन्म कुंडली को समझें",
        career: "अपनी करियर कुंडली को समझें",
        marriage: "मिलान के परिणाम को समझें",
        panchang: "आज का पंचांग समझें",
        muhurat: "सुझाए गए मुहूर्त को समझें"
      } as Record<Topic, string>)[topic] : item.title}</h2>
      <p className="mt-3 leading-relaxed">{hi ? ({
        kundli: "जन्म कुंडली आपके दिए गए जन्म-समय और स्थान पर आकाश में ग्रहों की स्थिति का नक्शा है। इसमें दिखाई गई स्थितियाँ गणना से निकलती हैं। उनका पारंपरिक अर्थ कई बातों को साथ देखकर समझा जाता है—किसी एक संख्या से नहीं।",
        career: "पराशरी ज्योतिष में करियर को समझने के लिए केवल एक ग्रह या एक भाव नहीं देखा जाता। D1 के संबंधित भाव, D10 कुंडली, ग्रहों की स्थिति और दशा को साथ में देखा जाता है। यहाँ दी गई गणनाएँ विश्लेषण का आधार हैं, आपके करियर का अंतिम फैसला नहीं।",
        marriage: "अष्टकूट मिलान में जन्म कुंडली के कुछ कारकों, खासकर चंद्रमा की राशि और नक्षत्र, की आठ पारंपरिक श्रेणियों में तुलना की जाती है। कुल अंक एक पारंपरिक संकेत हैं—प्रेम, स्वभाव, सुरक्षा या रिश्ते के भविष्य का माप नहीं।",
        panchang: "पंचांग किसी तारीख और स्थान के लिए पारंपरिक कैलेंडर की पाँच मुख्य बातों का विवरण देता है। स्थान बदलने पर समय भी बदल सकता है, क्योंकि सूर्योदय, सूर्यास्त और सूर्य-चंद्रमा की स्थिति स्थान पर निर्भर करती है।",
        muhurat: "मुहूर्त किसी विशेष काम के लिए पारंपरिक कैलेंडर नियमों से चुना गया समय होता है। MEDHODYA चुने गए स्थान, काम और नियमों के आधार पर समय खोजता है। यह नियमों से निकला सुझाव है, सफलता की गारंटी नहीं।"
      } as Record<Topic, string>)[topic] : item.intro}</p>
      <div className="mt-5 grid gap-5 md:grid-cols-2">
        {item.sections.map(([heading, body], index) => {
          const hindiHeadings: Record<Topic, string[]> = {
            kundli: ["लग्न से शुरुआत करें", "ग्रह और राशियाँ", "बारह भाव", "नक्षत्र और पद", "D1, D9 और D10", "पूरी कुंडली को साथ कैसे समझें"],
            career: ["दसवाँ भाव: काम और जिम्मेदारी", "दूसरा, छठा और ग्यारहवाँ भाव", "D10: दशांश कुंडली", "ग्रहों का प्रभाव", "विंशोत्तरी दशा: समय के चरण", "एक उपयोगी निष्कर्ष कैसा होना चाहिए"],
            marriage: ["अंक क्या बताते हैं", "आठ कूट अलग-अलग क्यों हैं", "अपवाद और अलग परंपराएँ", "यह गणना क्या तय नहीं कर सकती"],
            panchang: ["तिथि", "वार", "नक्षत्र", "योग और करण", "सूर्योदय, सूर्यास्त और विशेष समय", "स्थान और पद्धति क्यों मायने रखते हैं"],
            muhurat: ["काम के अनुसार नियम क्यों बदलते हैं", "हर परिणाम में तिथि और नक्षत्र", "समय शुरू और खत्म क्यों होता है", "सावधानियाँ और न मिलने वाली तारीखें", "स्थानीय समय और अंतिम जाँच"]
          };
          return <article key={heading} className="border-t border-line pt-3">
            <h3 className="font-bold">{hi ? hindiHeadings[topic][index] : heading}</h3>
            <p className="mt-2 text-sm leading-relaxed text-soft">{hi ? ({
              kundli: [
                "लग्न वह राशि है जो आपके जन्म के समय और स्थान पर पूर्व दिशा में उभर रही थी। ज्योतिष में इसी से बारह भाव गिने जाते हैं। जन्म समय गलत या अधूरा हो तो लग्न और भाव बदल सकते हैं, इसलिए ऐसे निष्कर्ष सावधानी से समझने चाहिए।",
                "ग्रह बताता है कि किस ज्योतिषीय ग्रह की बात हो रही है और राशि बताती है कि वह किस राशि-क्षेत्र में था। कोई राशि अपने आप में अच्छी या बुरी नहीं होती। पारंपरिक व्याख्या में ग्रह की भूमिका, राशि, भाव, संबंध और पूरी कुंडली देखी जाती है।",
                "भाव कुंडली के बारह हिस्से हैं, जिन्हें चुनी गई पद्धति के अनुसार लग्न से गिना जाता है। हर भाव जीवन के एक क्षेत्र से जुड़ा माना जाता है। केवल भाव संख्या से निष्कर्ष नहीं निकाला जाता; उसके स्वामी, उसमें बैठे ग्रह और अन्य संबंध भी देखे जाते हैं।",
                "राशि चक्र को 27 नक्षत्रों में बाँटा जाता है और हर नक्षत्र के चार पद होते हैं। चंद्रमा का नक्षत्र विंशोत्तरी दशा की शुरुआत तय करने में भी काम आता है। केवल नक्षत्र का नाम किसी व्यक्ति के स्वभाव या भविष्य का पूरा वर्णन नहीं है।",
                "D1 मुख्य जन्म कुंडली है। D9 नवांश और D10 दशांश राशि को छोटे भागों में बाँटकर निकाले गए विभाजित चार्ट हैं। ये अलग जन्म कुंडलियाँ या भविष्य की गारंटी नहीं हैं। इनका उपयोग प्रश्न और संबंधित नियमों पर निर्भर करता है।",
                "सही अध्ययन में कई संबंधित संकेतों को साथ देखा जाता है—क्या वे एक-दूसरे का समर्थन करते हैं, क्या कोई दूसरा संकेत अर्थ बदलता है, और जन्म समय कितना भरोसेमंद है। किसी एक स्थिति से जीवन के बारे में पक्का दावा नहीं करना चाहिए।"
              ],
              career: [
                "दसवें भाव को पारंपरिक रूप से पेशे, जिम्मेदारी, काम और सार्वजनिक भूमिका के लिए देखा जाता है। इसकी राशि, स्वामी, इसमें बैठे ग्रह और दूसरे संबंध साथ में देखे जाते हैं। केवल भाव संख्या यह नहीं बताती कि आपको कौन-सी नौकरी लेनी चाहिए या पदोन्नति मिलेगी।",
                "करियर अध्ययन में दूसरे भाव को संसाधन और संचित आय, छठे को सेवा, जिम्मेदारियों और प्रतिस्पर्धा, तथा ग्यारहवें को लाभ और नेटवर्क से जोड़कर देखा जाता है। ये पारंपरिक संबंध हैं। इन्हें व्यक्तिगत निष्कर्ष बनाने के लिए प्रमाणित नियम और पूरी कुंडली चाहिए।",
                "D10 एक विभाजित कुंडली है, जिसका उपयोग पेशे और काम से जुड़े विषयों को विस्तार से देखने के लिए किया जाता है। जन्म समय में थोड़ा अंतर भी इसके स्थान बदल सकता है। समय अनुमानित हो तो रिपोर्ट को बताना चाहिए कि कौन-से D10 संकेत बदल सकते हैं।",
                "सूर्य, शनि, बुध, गुरु और अन्य ग्रहों को विशेष करियर नियमों के तहत देखा जा सकता है। उनका अर्थ भाव स्वामित्व, स्थिति, बल, संबंध और पूरी कुंडली पर निर्भर करता है। ग्रह का सामान्य परिचय व्यक्तिगत करियर निष्कर्ष नहीं है।",
                "दशा चंद्रमा के नक्षत्र से शुरू होने वाली पारंपरिक ग्रह-अवधि पद्धति है। महादशा बड़ा समय-चरण और अंतर्दशा उसके भीतर छोटा चरण बताती है। तारीखें गणना से मिलती हैं; करियर पर उनका अर्थ बताने के लिए अलग, स्रोत-सहित और विशेषज्ञ द्वारा जाँचा गया नियम चाहिए।",
                "अच्छी रिपोर्ट बताती है कि कौन-से संकेत किसी विचार का समर्थन करते हैं, कौन-से उसे जटिल बनाते हैं, किस समय-सीमा की बात हो रही है और कितनी अनिश्चितता है। नौकरी, पदोन्नति, वेतन, व्यापार या किसी घटना की तारीख की गारंटी नहीं देनी चाहिए।"
              ],
              marriage: [
                "हर कूट के अधिकतम अंक तय होते हैं। परिणाम बताता है कि चुनी गई मिलान पद्धति में दोनों कुंडलियों की तुलना से कितने अंक मिले। अधिक अंक सुखी विवाह की गारंटी नहीं हैं और कम अंक रिश्ते के असफल होने का प्रमाण नहीं हैं।",
                "हर कूट एक अलग पारंपरिक पहलू देखता है। उसे अलग से पढ़ें: क्या तुलना हुई, अधिकतम कितने अंक थे, कितने मिले और क्यों। कुल अंक अलग-अलग श्रेणियों के महत्वपूर्ण अंतर छिपा सकते हैं।",
                "कुछ नियमों में अपवाद होते हैं या अलग ग्रंथों और क्षेत्रीय परंपराओं में अलग तरीके अपनाए जाते हैं। यदि परिणाम में अपवाद या अंक-सीमा दिखे, तो उसे साफ-साफ समझाना चाहिए।",
                "यह अंक आपसी बातचीत, सम्मान, सहमति, साझा लक्ष्य, भावनात्मक सुरक्षा, आर्थिक अपेक्षाओं या व्यवहार को नहीं मापते। ये वास्तविक जीवन के पहलू बहुत महत्वपूर्ण हैं और उन पर खुलकर बात करनी चाहिए।"
              ],
              panchang: [
                "तिथि सूर्य और चंद्रमा के बीच कोणीय दूरी पर आधारित चंद्र दिवस है। यह हमेशा अंग्रेज़ी कैलेंडर की तारीख के बराबर नहीं होती और दिन के बीच में शुरू या समाप्त हो सकती है। रिपोर्ट उसका लागू रहने का समय दिखाती है।",
                "वार स्थानीय कैलेंडर का सप्ताह-दिन है। यह परिचित सात-दिन का चक्र है, जिसे ज्योतिष और हिंदू पंचांग परंपरा में ग्रहों से भी जोड़ा जाता है।",
                "चंद्रमा की स्थिति को 27 नक्षत्रों में बाँटा जाता है। एक दिन में नक्षत्र बदल सकता है, इसलिए रिपोर्ट एक से अधिक समय-अवधि और बदलाव का समय दिखा सकती है।",
                "योग सूर्य और चंद्रमा की संयुक्त स्थिति से निकाला जाता है। करण एक तिथि का आधा भाग है। दोनों पंचांग के अंग हैं; अकेले इनके आधार पर किसी परिणाम की गारंटी नहीं दी जा सकती।",
                "राहु काल, यमगण्ड और गुलिक स्थानीय दिन के प्रकाश-अवधि से निकाले गए पारंपरिक समय हैं। इसलिए उनका समय स्थान और तारीख के साथ बदलता है। इन्हें परंपरागत मार्गदर्शन समझें, वैज्ञानिक रूप से सिद्ध खतरे का समय नहीं।",
                "चुना गया स्थान स्थानीय क्षितिज और समय क्षेत्र तय करता है। महीने के नाम और कुछ नियम परंपराओं के अनुसार बदल सकते हैं; रिपोर्ट में दी गई पद्धति और संस्करण बताते हैं कि कौन-सी गणना अपनाई गई।"
              ],
              muhurat: [
                "अलग कामों के लिए अलग पारंपरिक कसौटियाँ हो सकती हैं। विवाह, गृह प्रवेश, यात्रा या किसी अन्य काम के नियम एक जैसे मान लेना सही नहीं है।",
                "दिए गए तिथि और नक्षत्र बताते हैं कि सुझाए गए समय में कौन-सी चंद्र-पंचांग अवधि चल रही है। इससे उस समय का कैलेंडर संदर्भ समझ आता है।",
                "मुहूर्त केवल तारीख नहीं, बल्कि समय-अंतराल है। उसकी सीमा लागू गणना नियमों से तय होती है और वह स्थानीय तारीख बदलने के पार भी जा सकती है। तारीख और स्थानीय समय साथ पढ़ें।",
                "सावधानी का संकेत बताता है कि मौजूदा नियमों में किसी बात पर ध्यान देना चाहिए। सूची में तारीख न होने का अर्थ यह नहीं कि पूरा दिन हर काम के लिए अशुभ है।",
                "चुना गया शहर सूर्योदय-आधारित गणना और स्थानीय समय को प्रभावित करता है। महत्वपूर्ण निर्णय से पहले व्यावहारिक बातों की पुष्टि करें और परिवार की अतिरिक्त परंपराओं के लिए विश्वसनीय जानकार से सलाह लें।"
              ]
            } as Record<Topic, string[]>)[topic][index] : body}</p>
          </article>;
        })}
      </div>
      <div className="mt-6 border-t border-line pt-4">
        <h3 className="font-bold">{hi ? "ज़रूरी बात" : "Important context"}</h3>
        <p className="mt-2 text-sm leading-relaxed text-soft">{hi ? ({
          kundli: "यहाँ दिखाई गई स्थितियाँ चुनी गई गणना पद्धति के अनुसार हैं। पारंपरिक अर्थ अलग-अलग ज्योतिष परंपराओं में बदल सकते हैं और वैज्ञानिक रूप से सिद्ध भविष्यवाणियाँ नहीं हैं। स्रोत-आधारित व्याख्या में ग्रंथ और समीक्षा की स्थिति बताई जाएगी।",
          career: "यह पराशरी ज्योतिष की पारंपरिक पद्धति है, रोजगार के परिणामों की वैज्ञानिक रूप से प्रमाणित भविष्यवाणी नहीं। यह पेज एक ग्रंथ का एक अध्याय, उसके स्रोत के साथ बताता है। किसी ज्योतिष विशेषज्ञ ने इसकी पुष्टि अभी नहीं की है, और यहाँ कोई निजी भविष्यवाणी नहीं है।",
          marriage: "यह पारंपरिक मिलान पद्धति है, वैज्ञानिक रूप से प्रमाणित रिश्ते की जाँच नहीं। इसे बातचीत में मदद के लिए उपयोग करें, किसी पर दबाव डालने, कलंक लगाने या किसी की ओर से निर्णय लेने के लिए नहीं।",
          panchang: "पंचांग के मान चुने गए स्थान और तारीख के लिए गणना किए जाते हैं। पारंपरिक व्याख्या सांस्कृतिक और धार्मिक मार्गदर्शन है; यह किसी काम की सफलता या असफलता का वैज्ञानिक दावा नहीं है।",
          muhurat: "मुहूर्त चयन दर्ज पारंपरिक नियमों पर आधारित है। यह किसी घटना के परिणाम की भविष्यवाणी या गारंटी नहीं देता। परिणाम में पद्धति, नियमों का संस्करण और सावधानियाँ स्पष्ट होनी चाहिए।"
        } as Record<Topic, string>)[topic] : item.note}</p>
      </div>
    </section>
  );
}
