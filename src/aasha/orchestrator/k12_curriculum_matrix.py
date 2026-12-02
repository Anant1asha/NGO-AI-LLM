"""
K-12 NEP 2020 Curriculum Matrix & Competency Scaffolding (Nursery-Class 12)
Defines stage-appropriate pedagogy, simulation tiers, bilingual Hindi/English Q&A
with 4-tier progressive hints (H1->H4) and zero-spoiler misconception feedback (m_en/m_hi),
low-literacy audio hooks, and finger-scratchpad settings across all 4 NEP stages:
  - FOUNDATIONAL_K_2 (Nursery-Class 2)
  - PREPARATORY_3_5 (Class 3-5)
  - MIDDLE_6_8 (Class 6-8)
  - SECONDARY_9_12 (Class 9-12)
"""
from __future__ import annotations

from typing import Any, Dict, List


NEP_STAGE_PROFILES: Dict[str, Dict[str, Any]] = {
    "FOUNDATIONAL_K_2": {
        "grades": (-2, 2),
        "pedagogy": "Tactile, audio-first play, visual counting & phonics",
        "preferred_tier": "TIER_1_OSS_REPO",
        "default_engine": "GCompris",
        "audio_first": True,
        "scratchpad_enabled": True,
    },
    "PREPARATORY_3_5": {
        "grades": (3, 5),
        "pedagogy": "Guided discovery, visual manipulatives & everyday science",
        "preferred_tier": "TIER_1_OSS_REPO",
        "default_engine": "Sugarizer",
        "audio_first": True,
        "scratchpad_enabled": True,
    },
    "MIDDLE_6_8": {
        "grades": (6, 8),
        "pedagogy": "Interactive STEM inquiry, algebra plots & PhET virtual labs",
        "preferred_tier": "TIER_2_PHET_HTML5",
        "default_engine": "PhET-HTML5-Wrapped",
        "audio_first": False,
        "scratchpad_enabled": True,
    },
    "SECONDARY_9_12": {
        "grades": (9, 12),
        "pedagogy": "3D spatial/molecular labs, circuit analysis & board-exam mastery",
        "preferred_tier": "TIER_3_THREEJS_DRACO",
        "default_engine": "Three.js + Draco-GLB + WebAudio",
        "audio_first": False,
        "scratchpad_enabled": True,
    },
}


CHAPTER_QA_BANK: Dict[str, List[Dict[str, Any]]] = {
    "NCERT-G01-MATH-COUNT": [
        {
            "id": "Q1-G01-COUNT",
            "en": "Meera has 7 mangoes in a basket and picks 5 more. How many mangoes are there in total?",
            "hi": "मीरा की टोकरी में 7 आम हैं और वह 5 आम और रखती है। अब कुल कितने आम हैं?",
            "options_en": ["12 mangoes", "11 mangoes", "2 mangoes"],
            "options_hi": ["12 आम", "11 आम", "2 आम"],
            "correct_index": 0,
            "hints_en": [
                "H1: Start from 7 and count forward.",
                "H2: Make a group of 10 first: 7 + 3 = 10.",
                "H3: Add the remaining 2 from 5 to your group of 10.",
                "H4: 10 + 2 gives one ten and two ones.",
            ],
            "hints_hi": [
                "H1: 7 से आगे गिनती शुरू करें।",
                "H2: पहले 10 का बंडल बनाएं: 7 + 3 = 10।",
                "H3: अब 5 में से बचे 2 को 10 में जोड़ें।",
                "H4: एक दहाई और दो इकाई मिलकर कुल संख्या बनती है।",
            ],
            "m_en": [
                "",
                "Misconception check: Recount carefully after 7 so you do not stop one step early.",
                "Misconception check: Picking more mangoes increases the total rather than taking away.",
            ],
            "m_hi": [
                "",
                "भ्रम जांच: 7 के बाद पांच कदम आगे ध्यान से गिनें।",
                "भ्रम जांच: आम रखने से संख्या घटती नहीं, बढ़ती है।",
            ],
        },
        {
            "id": "Q2-G01-TENS",
            "en": "How is the number 16 grouped into tens and ones?",
            "hi": "संख्या 16 को दहाई और इकाई में कैसे बाँटते हैं?",
            "options_en": ["1 ten and 6 ones", "6 tens and 1 one", "16 tens and 0 ones"],
            "options_hi": ["1 दहाई और 6 इकाई", "6 दहाई और 1 इकाई", "16 दहाई और 0 इकाई"],
            "correct_index": 0,
            "hints_en": [
                "H1: Look at the left digit and right digit of 16.",
                "H2: The left place counts bundles of 10.",
                "H3: The right place counts loose single units.",
                "H4: Check 10 + 6 = 16 using the dot-grid simulator.",
            ],
            "hints_hi": [
                "H1: 16 के बाएँ और दाएँ अंक को देखें।",
                "H2: बायाँ स्थान 10 के बंडलों की गिनती बताता है।",
                "H3: दायाँ स्थान खुली इकाइयों की गिनती बताता है।",
                "H4: सिमुलेटर में 10 + 6 के समूह की जाँच करें।",
            ],
            "m_en": [
                "",
                "Misconception check: Swapping place values turns 16 into 61.",
                "Misconception check: 16 tens would equal 160, not 16.",
            ],
            "m_hi": [
                "",
                "भ्रम जांच: स्थान बदलने पर 16 की जगह 61 बन जाता है।",
                "भ्रम जांच: 16 दहाई का मान 160 होगा, 16 नहीं।",
            ],
        },
    ],
    "NCERT-G04-MATH-FRACTIONS": [
        {
            "id": "Q1-G04-HALF",
            "en": "A roti is cut into 4 equal quarters and Riya eats 2 quarters. What fraction did she eat?",
            "hi": "एक रोटी के 4 बराबर भाग किए गए और रिया ने 2 भाग खाए। उसने कितना भिन्न खाया?",
            "options_en": ["2/4, which equals 1/2", "4/2, which equals 2 rotis", "1/4 of the roti"],
            "options_hi": ["2/4, जो 1/2 के बराबर है", "4/2, जो 2 रोटियाँ हैं", "रोटी का 1/4"],
            "correct_index": 0,
            "hints_en": [
                "H1: Total equal parts go in the denominator (bottom).",
                "H2: Parts eaten go in the numerator (top).",
                "H3: Divide both numerator and denominator of 2/4 by 2.",
                "H4: Compare the shaded area of 2/4 and 1/2 in the fraction bar.",
            ],
            "hints_hi": [
                "H1: कुल बराबर भाग हर (नीचे) में आते हैं।",
                "H2: खाए गए भाग अंश (ऊपर) में आते हैं।",
                "H3: 2/4 के अंश और हर दोनों को 2 से भाग दें।",
                "H4: फ्रैक्शन बार में 2/4 और 1/2 के छायांकित भाग की तुलना करें।",
            ],
            "m_en": [
                "",
                "Misconception check: Putting total parts on top reverses the fraction (> 1 whole).",
                "Misconception check: 1/4 means only 1 part eaten, not 2 parts.",
            ],
            "m_hi": [
                "",
                "भ्रम जांच: कुल भाग ऊपर रखने से भिन्न उलट जाता है।",
                "भ्रम जांच: 1/4 का अर्थ केवल 1 भाग है, 2 भाग नहीं।",
            ],
        },
        {
            "id": "Q2-G04-COMPARE",
            "en": "Which is larger: 1/3 of a chocolate bar or 1/6 of the same chocolate bar?",
            "hi": "एक ही चॉकलेट बार का 1/3 बड़ा है या 1/6?",
            "options_en": ["1/3 is larger because fewer equal cuts mean bigger pieces", "1/6 is larger because 6 > 3", "Both are always equal"],
            "options_hi": ["1/3 बड़ा है क्योंकि कम बराबर टुकड़ों का आकार बड़ा होता है", "1/6 बड़ा है क्योंकि 6 > 3", "दोनों हमेशा बराबर हैं"],
            "correct_index": 0,
            "hints_en": [
                "H1: Imagine sharing one bar among 3 friends vs 6 friends.",
                "H2: With the same numerator (1), look at piece size.",
                "H3: More equal divisions make each single piece smaller.",
                "H4: Slide the denominator control in the simulator to compare 1/3 and 1/6.",
            ],
            "hints_hi": [
                "H1: एक ही बार को 3 दोस्तों बनाम 6 दोस्तों में बांटकर सोचें।",
                "H2: समान अंश (1) होने पर प्रत्येक टुकड़े का आकार देखें।",
                "H3: अधिक बराबर भाग करने पर हर टुकड़ा छोटा हो जाता है।",
                "H4: सिमुलेटर में हर बदलकर 1/3 और 1/6 के आकार देखें।",
            ],
            "m_en": [
                "",
                "Misconception check: Comparing denominators like whole numbers ignores that sharing among more people shrinks each share.",
                "Misconception check: Equal numerators with different denominators do not yield equal shares.",
            ],
            "m_hi": [
                "",
                "भ्रम जांच: हर को पूर्ण संख्या की तरह बड़ा मानने से टुकड़े का छोटा आकार छूट जाता है।",
                "भ्रम जांच: अलग-अलग हर होने पर एक ही अंश के हिस्से बराबर नहीं होते।",
            ],
        },
    ],
    "NCERT-G06-MATH-FRACTIONS": [
        {
            "id": "Q1-G06-EQUIV",
            "en": "Which fraction is equivalent to 3/4?",
            "hi": "निम्नलिखित में से कौन-सा भिन्न 3/4 के तुल्य है?",
            "options_en": ["9/12", "6/10", "4/3"],
            "options_hi": ["9/12", "6/10", "4/3"],
            "correct_index": 0,
            "hints_en": [
                "H1: Equivalent fractions multiply numerator and denominator by the same nonzero integer.",
                "H2: Test multiplying 3 and 4 by 3.",
                "H3: Check 3 * 3 in the numerator and 4 * 3 in the denominator.",
                "H4: Verify both simplify to the same shaded length on the fraction bar.",
            ],
            "hints_hi": [
                "H1: तुल्य भिन्न में अंश और हर को एक ही अशून्य संख्या से गुणा करते हैं।",
                "H2: 3 और 4 दोनों को 3 से गुणा करके देखें।",
                "H3: अंश में 3*3 और हर में 4*3 की जाँच करें।",
                "H4: फ्रैक्शन बार पर दोनों की समान लंबाई देखें।",
            ],
            "m_en": [
                "",
                "Misconception check: Multiplying top by 2 and adding 6 to bottom breaks proportionality.",
                "Misconception check: Swapping numerator and denominator forms the reciprocal, not an equivalent fraction.",
            ],
            "m_hi": [
                "",
                "भ्रम जांच: अंश और हर में अलग-अलग नियम लगाने से अनुपात बदल जाता है।",
                "भ्रम जांच: अंश और हर पलटने से व्युत्क्रम बनता है, तुल्य भिन्न नहीं।",
            ],
        },
        {
            "id": "Q2-G06-ADD",
            "en": "What is the sum 2/5 + 1/5?",
            "hi": "2/5 + 1/5 का योग क्या होगा?",
            "options_en": ["3/5", "3/10", "2/25"],
            "options_hi": ["3/5", "3/10", "2/25"],
            "correct_index": 0,
            "hints_en": [
                "H1: Both fractions already have a common denominator (like fractions).",
                "H2: Keep the denominator unchanged when adding like fractions.",
                "H3: Add only the numerators: 2 + 1.",
                "H4: Place the summed numerator over 5.",
            ],
            "hints_hi": [
                "H1: दोनों भिन्नों का हर समान है (समान हर वाले भिन्न)।",
                "H2: समान हर वाले भिन्नों को जोड़ते समय हर वही रहता है।",
                "H3: केवल अंशों को जोड़ें: 2 + 1।",
                "H4: प्राप्त योग को हर 5 के ऊपर रखें।",
            ],
            "m_en": [
                "",
                "Misconception check: Adding denominators (5 + 5 = 10) changes the unit size and shrinks the sum.",
                "Misconception check: Multiplying numerators and denominators performs multiplication, not addition.",
            ],
            "m_hi": [
                "",
                "भ्रम जांच: हरों को जोड़ने (5 + 5 = 10) से इकाई का आकार बदल जाता है।",
                "भ्रम जांच: अंश और हर का गुणा करने से गुणनफल मिलता है, योग नहीं।",
            ],
        },
    ],
    "NCERT-G07-SCI-ELECTRIC": [
        {
            "id": "Q1-G07-COIL",
            "en": "In an electric heater or iron, which property of current causes the nichrome coil to glow hot?",
            "hi": "इलेक्ट्रिक हीटर या आयरन में किस प्रभाव के कारण नाइक्रोम कॉइल गर्म होकर चमकती है?",
            "options_en": ["Heating effect of electric current (Joule heating)", "Magnetic repulsion only", "Static friction with air"],
            "options_hi": ["विद्युत धारा का ऊष्मीय प्रभाव", "केवल चुंबकीय प्रतिकर्षण", "हवा के साथ स्थैतिक घर्षण"],
            "correct_index": 0,
            "hints_en": [
                "H1: High-resistance nichrome resists electron flow.",
                "H2: Electrical energy converts into thermal energy inside the wire.",
                "H3: Recall the NCERT Class 7 effect named after heat generation.",
                "H4: Increase current in the circuit simulator to watch coil temperature rise.",
            ],
            "hints_hi": [
                "H1: उच्च प्रतिरोध वाला नाइक्रोम तार धारा के प्रवाह का विरोध करता है।",
                "H2: विद्युत ऊर्जा तार के भीतर ऊष्मा ऊर्जा में बदलती है।",
                "H3: कक्षा 7 NCERT में ऊष्मा उत्पन्न करने वाले प्रभाव को याद करें।",
                "H4: सर्किट सिमुलेटर में धारा बढ़ाकर कॉइल का तापमान देखें।",
            ],
            "m_en": [
                "",
                "Misconception check: Magnetic fields deflect compasses but do not directly explain glowing heater coils.",
                "Misconception check: Air friction does not heat stationary nichrome wires.",
            ],
            "m_hi": [
                "",
                "भ्रम जांच: चुंबकीय प्रभाव कम्पास सुई घुमाता है, हीटर कॉइल का तप्त होना नहीं समझाता।",
                "भ्रम जांच: स्थिर तार में हवा का घर्षण ऊष्मा का कारण नहीं है।",
            ],
        },
        {
            "id": "Q2-G07-FUSE",
            "en": "Why is a safety fuse wire made of a material with a low melting point?",
            "hi": "सुरक्षा फ़्यूज़ तार को कम गलनांक वाली धातु से क्यों बनाया जाता है?",
            "options_en": ["It melts quickly and breaks the circuit during excessive current", "It stores extra charge like a battery", "It increases voltage during short circuits"],
            "options_hi": ["अधिक धारा बहने पर यह तुरंत पिघलकर परिपथ तोड़ देता है", "यह बैटरी की तरह आवेश जमा करता है", "यह शॉर्ट सर्किट में वोल्टेज बढ़ाता है"],
            "correct_index": 0,
            "hints_en": [
                "H1: Think about what happens when too much current enters a home circuit.",
                "H2: Heat rises rapidly in the thin fuse wire.",
                "H3: To protect appliances, the fuse must open the circuit before wires catch fire.",
                "H4: A low melting point ensures fast circuit interruption.",
            ],
            "hints_hi": [
                "H1: सोचें कि घर के परिपथ में अचानक अधिक धारा आने पर क्या होता है।",
                "H2: पतले फ़्यूज़ तार में ऊष्मा तेजी से बढ़ती है।",
                "H3: उपकरण बचाने के लिए तारों में आग लगने से पहले परिपथ टूटना जरूरी है।",
                "H4: कम गलनांक के कारण फ़्यूज़ जल्दी पिघलकर परिपथ खोल देता है।",
            ],
            "m_en": [
                "",
                "Misconception check: Fuses are protective switches, not energy-storage cells.",
                "Misconception check: Fuses interrupt current; they never amplify voltage.",
            ],
            "m_hi": [
                "",
                "भ्रम जांच: फ़्यूज़ ऊर्जा संचय करने वाली बैटरी नहीं है।",
                "भ्रम जांच: फ़्यूज़ वोल्टेज नहीं बढ़ाता, बल्कि धारा रोकता है।",
            ],
        },
    ],
    "NCERT-G08-MATH-COMPARING-QUANTITIES": [
        {
            "id": "Q1-G08-CI",
            "en": "If Principal P = ₹1,000, rate R = 10% per annum compounded annually, what is the Amount after 2 years?",
            "hi": "यदि मूलधन P = ₹1,000 और वार्षिक चक्रवृद्धि ब्याज दर R = 10% है, तो 2 वर्ष बाद मिश्रधन कितना होगा?",
            "options_en": ["₹1,210", "₹1,200", "₹1,100"],
            "options_hi": ["₹1,210", "₹1,200", "₹1,100"],
            "correct_index": 0,
            "hints_en": [
                "H1: Use A = P * (1 + R/100)^n.",
                "H2: After Year 1, ₹1,000 + 10% = ₹1,100.",
                "H3: In Year 2, 10% interest is calculated on ₹1,100 (not ₹1,000).",
                "H4: ₹1,100 + ₹110 gives the compounded 2-year total.",
            ],
            "hints_hi": [
                "H1: सूत्र A = P * (1 + R/100)^n का उपयोग करें।",
                "H2: पहले वर्ष के बाद ₹1,000 + 10% = ₹1,100 होगा।",
                "H3: दूसरे वर्ष में 10% ब्याज ₹1,100 पर लगेगा (केवल ₹1,000 पर नहीं)।",
                "H4: ₹1,100 + ₹110 जोड़कर 2 वर्ष का कुल मिश्रधन निकालें।",
            ],
            "m_en": [
                "",
                "Misconception check: ₹1,200 is Simple Interest (₹100 + ₹100), which ignores interest earned on Year 1's interest.",
                "Misconception check: ₹1,100 is only the 1-year amount, not 2 years.",
            ],
            "m_hi": [
                "",
                "भ्रम जांच: ₹1,200 साधारण ब्याज का मान है जिसमें पहले वर्ष के ब्याज पर ब्याज नहीं जुड़ा।",
                "भ्रम जांच: ₹1,100 केवल 1 वर्ष का मिश्रधन है, 2 वर्ष का नहीं।",
            ],
        },
        {
            "id": "Q2-G08-DISCOUNT",
            "en": "A jacket with Marked Price ₹800 is sold at a 15% discount. What is its Sale Price?",
            "hi": "₹800 अंकित मूल्य वाली जैकेट पर 15% छूट देने पर विक्रय मूल्य क्या होगा?",
            "options_en": ["₹680", "₹785", "₹920"],
            "options_hi": ["₹680", "₹785", "₹920"],
            "correct_index": 0,
            "hints_en": [
                "H1: Discount % applies to the Marked Price (₹800).",
                "H2: Calculate 15% of 800 = (15/100) * 800 = ₹120.",
                "H3: Subtract the discount from Marked Price: 800 - 120.",
                "H4: Check 800 * 0.85 in the scratchpad.",
            ],
            "hints_hi": [
                "H1: छूट प्रतिशत हमेशा अंकित मूल्य (₹800) पर निकलता है।",
                "H2: 800 का 15% = (15/100) * 800 = ₹120 होगा।",
                "H3: अंकित मूल्य में से छूट घटाएं: 800 - 120।",
                "H4: स्क्रैचपैड पर 800 * 0.85 की जाँच करें।",
            ],
            "m_en": [
                "",
                "Misconception check: Subtracting 15 rupees directly instead of 15% of 800 treats percentage as a flat rupee amount.",
                "Misconception check: Adding 15% increases the price instead of applying a discount.",
            ],
            "m_hi": [
                "",
                "भ्रम जांच: सीधे ₹15 घटाने पर प्रतिशत को रुपये मानने की गलती होती है।",
                "भ्रम जांच: 15% जोड़ने से मूल्य बढ़ता है, छूट नहीं मिलती।",
            ],
        },
    ],
    "NCERT-G09-BIO-HEART-3D": [
        {
            "id": "Q1-G09-CHAMBER",
            "en": "Which chamber of the human heart pumps oxygenated blood to the entire body through the aorta?",
            "hi": "मानव हृदय का कौन-सा कक्ष महाधमनी (Aorta) द्वारा पूरे शरीर में ऑक्सीजनयुक्त रक्त पंप करता है?",
            "options_en": ["Left ventricle", "Right atrium", "Right ventricle"],
            "options_hi": ["बायाँ निलय (Left ventricle)", "दायाँ अलिंद (Right atrium)", "दायाँ निलय (Right ventricle)"],
            "correct_index": 0,
            "hints_en": [
                "H1: Oxygenated blood arrives from the lungs on the left side of the heart.",
                "H2: Ventricles pump blood out; atria receive blood.",
                "H3: The systemic chamber has the thickest muscular wall.",
                "H4: Follow the red systemic arrow exiting into the aorta in the heart diagram.",
            ],
            "hints_hi": [
                "H1: फेफड़ों से ऑक्सीजनयुक्त रक्त हृदय के बाएँ हिस्से में आता है।",
                "H2: निलय (Ventricles) रक्त बाहर पंप करते हैं, अलिंद प्राप्त करते हैं।",
                "H3: शरीर में पंप करने वाले कक्ष की मांसपेशीय दीवार सबसे मोटी होती है।",
                "H4: आरेख में महाधमनी में जाने वाले लाल तीर का अनुसरण करें।",
            ],
            "m_en": [
                "",
                "Misconception check: The right atrium receives deoxygenated blood from the body.",
                "Misconception check: The right ventricle pumps deoxygenated blood only to the lungs.",
            ],
            "m_hi": [
                "",
                "भ्रम जांच: दायाँ अलिंद शरीर से ऑक्सीजन-रहित रक्त प्राप्त करता है।",
                "भ्रम जांच: दायाँ निलय ऑक्सीजन-रहित रक्त केवल फेफड़ों तक भेजता है।",
            ],
        },
        {
            "id": "Q2-G09-VALVE",
            "en": "What is the primary role of valves inside the human heart?",
            "hi": "मानव हृदय के भीतर कपाटों (Valves) का मुख्य कार्य क्या है?",
            "options_en": ["Prevent backward flow of blood", "Produce red blood cells", "Digest glucose in plasma"],
            "options_hi": ["रक्त के विपरीत प्रवाह को रोकना", "लाल रक्त कणिकाएं बनाना", "प्लाज्मा में ग्लूकोज पचाना"],
            "correct_index": 0,
            "hints_en": [
                "H1: Think of one-way doors between atria and ventricles.",
                "H2: When ventricles contract strongly, blood must move forward into arteries.",
                "H3: Valves snap shut so blood does not leak backward.",
                "H4: That closing sound creates the 'lub-dub' heartbeat.",
            ],
            "hints_hi": [
                "H1: अलिंद और निलय के बीच एक-दिशा वाले दरवाजों की कल्पना करें।",
                "H2: निलय के सिकुड़ने पर रक्त केवल आगे धमनियों में जाना चाहिए।",
                "H3: कपाट बंद होकर रक्त को पीछे लौटने से रोकते हैं।",
                "H4: इन्हीं के बंद होने से 'लब-डब' की ध्वनि बनती है।",
            ],
            "m_en": [
                "",
                "Misconception check: Red blood cells are produced in bone marrow, not heart valves.",
                "Misconception check: Heart valves are mechanical flaps, not digestive enzymes.",
            ],
            "m_hi": [
                "",
                "भ्रम जांच: लाल रक्त कणिकाएं अस्थि मज्जा में बनती हैं, कपाटों में नहीं।",
                "भ्रम जांच: कपाट यांत्रिक द्वार हैं, पाचन अंग नहीं।",
            ],
        },
    ],
    "NCERT-G11-CHEM-BONDING": [
        {
            "id": "Q1-G11-VSEPR",
            "en": "According to VSEPR theory, why is the H-O-H bond angle in water (~104.5°) smaller than the tetrahedral angle (109.5°)?",
            "hi": "VSEPR सिद्धांत के अनुसार, जल (H2O) में H-O-H बंध कोण (~104.5°) चतुष्फलकीय कोण (109.5°) से कम क्यों होता है?",
            "options_en": [
                "Two lone pairs on oxygen repel bond pairs more strongly than bond pairs repel each other",
                "Oxygen has only two valence electrons",
                "Hydrogen atoms attract each other covalently",
            ],
            "options_hi": [
                "ऑक्सीजन पर दो एकाकी इलेक्ट्रॉन युग्म (lp) आबंध युग्मों (bp) को अधिक प्रतिकर्षित करते हैं",
                "ऑक्सीजन में केवल दो संयोजी इलेक्ट्रॉन होते हैं",
                "हाइड्रोजन परमाणु आपस में सहसंयोजक बंध बनाते हैं",
            ],
            "correct_index": 0,
            "hints_en": [
                "H1: Oxygen in H2O has 2 bond pairs and 2 lone pairs (4 electron pairs total).",
                "H2: Recall the VSEPR repulsion hierarchy: lp-lp > lp-bp > bp-bp.",
                "H3: Lone pairs occupy more angular space near the central oxygen nucleus.",
                "H4: Use the VSEPR lone-pair slider in the simulator to watch the angle compress.",
            ],
            "hints_hi": [
                "H1: H2O में ऑक्सीजन के पास 2 आबंध युग्म और 2 एकाकी युग्म (कुल 4 युग्म) होते हैं।",
                "H2: प्रतिकर्षण क्रम याद करें: lp-lp > lp-bp > bp-bp।",
                "H3: एकाकी युग्म केंद्रीय परमाणु के पास अधिक स्थान घेरते हैं।",
                "H4: सिमुलेटर में एकाकी युग्म स्लाइडर बदलकर कोण घटते हुए देखें।",
            ],
            "m_en": [
                "",
                "Misconception check: Oxygen is in Group 16 and has 6 valence electrons, not 2.",
                "Misconception check: The two H atoms are bonded to O, not covalently bonded to each other.",
            ],
            "m_hi": [
                "",
                "भ्रम जांच: ऑक्सीजन वर्ग 16 का तत्व है और इसमें 6 संयोजी इलेक्ट्रॉन होते हैं।",
                "भ्रम जांच: दोनों हाइड्रोजन परमाणु ऑक्सीजन से जुड़े हैं, आपस में नहीं।",
            ],
        },
        {
            "id": "Q2-G11-HYB",
            "en": "What is the hybridization of carbon in methane (CH4) and its ideal bond angle?",
            "hi": "मीथेन (CH4) में कार्बन का संकरण और आदर्श बंध कोण क्या है?",
            "options_en": ["sp3 hybridization, 109.5°", "sp2 hybridization, 120°", "sp hybridization, 180°"],
            "options_hi": ["sp3 संकरण, 109.5°", "sp2 संकरण, 120°", "sp संकरण, 180°"],
            "correct_index": 0,
            "hints_en": [
                "H1: Count the sigma bonds around carbon in CH4 (4 sigma bonds, 0 lone pairs).",
                "H2: Four equivalent hybrid orbitals mix one s and three p orbitals.",
                "H3: Four equal electron pairs arrange in a regular tetrahedron.",
                "H4: Check the tetrahedral angle on the VSEPR canvas.",
            ],
            "hints_hi": [
                "H1: CH4 में कार्बन के चारों ओर 4 सिग्मा बंध और 0 एकाकी युग्म हैं।",
                "H2: एक s और तीन p कक्षक मिलकर चार संकर कक्षक बनाते हैं।",
                "H3: चार समान इलेक्ट्रॉन युग्म समचतुष्फलकीय ज्यामिति बनाते हैं।",
                "H4: VSEPR कैनवास पर चतुष्फलकीय कोण की जाँच करें।",
            ],
            "m_en": [
                "",
                "Misconception check: sp2 (120°) corresponds to 3 electron domains such as BF3 or ethene.",
                "Misconception check: sp (180°) corresponds to 2 linear domains such as BeCl2 or ethyne.",
            ],
            "m_hi": [
                "",
                "भ्रम जांच: sp2 (120°) तीन इलेक्ट्रॉन क्षेत्रों (जैसे BF3) में होता है।",
                "भ्रम जांच: sp (180°) दो रेखीय क्षेत्रों (जैसे BeCl2) में होता है।",
            ],
        },
    ],
    "NCERT-G12-PHY-ELECTROSTATICS": [
        {
            "id": "Q1-G12-GAUSS",
            "en": "If the radius of a closed Gaussian sphere enclosing a point charge +q is doubled, what happens to the total electric flux through the sphere?",
            "hi": "यदि +q आवेश को घेरने वाले बंद गाउसीय गोले की त्रिज्या दोगुनी कर दी जाए, तो गोले से गुजरने वाले कुल विद्युत फ्लक्स पर क्या प्रभाव पड़ेगा?",
            "options_en": [
                "Remains unchanged (q / epsilon_0)",
                "Decreases to one-fourth (1/4)",
                "Doubles (2 * q / epsilon_0)",
            ],
            "options_hi": [
                "अपरिवर्तित रहता है (q / epsilon_0)",
                "एक-चौथाई (1/4) हो जाता है",
                "दोगुना हो जाता है",
            ],
            "correct_index": 0,
            "hints_en": [
                "H1: Apply Gauss's Law: Phi_E = q_enclosed / epsilon_0.",
                "H2: Notice that E drops as 1/r^2 while surface area 4*pi*r^2 grows as r^2.",
                "H3: The r^2 factors cancel in the surface integral E * A.",
                "H4: Increase radius r in the Electrostatics simulator and watch total flux.",
            ],
            "hints_hi": [
                "H1: गाउस का नियम लगाएं: Phi_E = q_enclosed / epsilon_0।",
                "H2: क्षेत्र E, 1/r^2 से घटता है जबकि पृष्ठ क्षेत्रफल 4*pi*r^2, r^2 से बढ़ता है।",
                "H3: E * A के गुणनफल में r^2 आपस में कट जाता है।",
                "H4: सिमुलेटर में त्रिज्या r बढ़ाकर कुल फ्लक्स का मान देखें।",
            ],
            "m_en": [
                "",
                "Misconception check: Electric field magnitude E decreases as 1/r^2, but total flux integrates E over the larger area.",
                "Misconception check: Increasing surface area does not double flux because field strength weakens at larger radius.",
            ],
            "m_hi": [
                "",
                "भ्रम जांच: विद्युत क्षेत्र E (1/r^2 से) घटता है, पर कुल फ्लक्स क्षेत्रफल से गुणा होने पर नियत रहता है।",
                "भ्रम जांच: क्षेत्रफल बढ़ने के साथ E कमजोर भी होता है, इसलिए फ्लक्स दोगुना नहीं होता।",
            ],
        },
        {
            "id": "Q2-G12-COULOMB",
            "en": "Two point charges are separated by distance r. If the distance is halved to r/2, how does the electrostatic force change?",
            "hi": "दो बिंदु आवेश r दूरी पर रखे हैं। यदि दूरी आधी (r/2) कर दी जाए, तो स्थिरवैद्युत बल कितना हो जाएगा?",
            "options_en": ["Becomes 4 times larger", "Becomes 2 times larger", "Becomes 1/4 times smaller"],
            "options_hi": ["4 गुना हो जाएगा", "2 गुना हो जाएगा", "1/4 गुना हो जाएगा"],
            "correct_index": 0,
            "hints_en": [
                "H1: Coulomb's law states F = k * q1 * q2 / r^2.",
                "H2: Substitute (r/2) in place of r in the denominator.",
                "H3: (r/2)^2 equals r^2 / 4.",
                "H4: Dividing by 1/4 multiplies the force by 4.",
            ],
            "hints_hi": [
                "H1: कूलॉम का नियम है: F = k * q1 * q2 / r^2।",
                "H2: हर में r के स्थान पर (r/2) रखें।",
                "H3: (r/2)^2 का मान r^2 / 4 होता है।",
                "H4: 1/4 से भाग देने पर बल 4 गुना हो जाता है।",
            ],
            "m_en": [
                "",
                "Misconception check: Force follows an inverse-square (1/r^2) law, not linear 1/r.",
                "Misconception check: Bringing charges closer increases attraction/repulsion, rather than weakening it.",
            ],
            "m_hi": [
                "",
                "भ्रम जांच: बल 1/r^2 के व्युत्क्रमानुपाती है, केवल 1/r के नहीं।",
                "भ्रम जांच: आवेशों को पास लाने पर बल घटता नहीं, बढ़ता है।",
            ],
        },
    ],
}


def resolve_nep_stage(grade: int) -> str:
    g = int(grade)
    if g <= 2:
        return "FOUNDATIONAL_K_2"
    if g <= 5:
        return "PREPARATORY_3_5"
    if g <= 8:
        return "MIDDLE_6_8"
    return "SECONDARY_9_12"


def generate_k12_bilingual_qa(
    subject: str,
    grade: int,
    topic: str,
    chapter_id: str | None = None,
) -> List[Dict[str, Any]]:
    cid = str(chapter_id or "").strip().upper()
    if cid in CHAPTER_QA_BANK:
        return CHAPTER_QA_BANK[cid]

    stage = resolve_nep_stage(grade)
    return [
        {
            "id": f"Q1-{stage}",
            "en": f"[Concept] In {topic} (Class {grade}), what happens when you adjust the primary simulation parameter?",
            "hi": f"[अवधारणा] {topic} (कक्षा {grade}) में, जब आप मुख्य सिमुलेशन मान बदलते हैं तो क्या होता है?",
            "options_en": ["System response scales predictably", "No physical or mathematical change", "External network required"],
            "options_hi": ["सिस्टम का परिणाम नियम के अनुसार बदलता है", "कोई परिवर्तन नहीं होता", "बाहरी इंटरनेट आवश्यक है"],
            "correct_index": 0,
            "hints_en": [
                "H1: Observe the live Canvas2D simulation above the quiz.",
                "H2: Move the simulation slider from 20 to 80.",
                "H3: Compare the numerical readout before and after sliding.",
                "H4: The offline simulation updates deterministically without internet.",
            ],
            "hints_hi": [
                "H1: क्विज़ के ऊपर लाइव Canvas2D सिमुलेशन देखें।",
                "H2: सिमुलेशन स्लाइडर को 20 से 80 तक खिसकाएं।",
                "H3: स्लाइडर बदलने से पहले और बाद के मान की तुलना करें।",
                "H4: ऑफ़लाइन सिमुलेशन बिना इंटरनेट के नियम के अनुसार बदलता है।",
            ],
            "m_en": [
                "",
                "Misconception check: The live Canvas2D readout changes immediately with the parameter.",
                "Misconception check: AASHA Arena runs 100% offline with zero network calls.",
            ],
            "m_hi": [
                "",
                "भ्रम जांच: पैरामीटर बदलने पर सिमुलेशन का मान तुरंत बदलता है।",
                "भ्रम जांच: यह मॉड्यूल 100% ऑफ़लाइन चलता है।",
            ],
        },
        {
            "id": f"Q2-{stage}",
            "en": f"[Application] Which offline tool lets you verify {topic} calculations step-by-step without internet?",
            "hi": f"[अनुप्रयोग] कौन-सा ऑफ़लाइन टूल आपको बिना इंटरनेट {topic} की गणना चरण-दर-चरण जाँचने देता है?",
            "options_en": ["Built-in Scratchpad & Simulation Lab", "Cloud-only API", "Disabled offline mode"],
            "options_hi": ["इन-बिल्ट स्क्रैचपैड और सिमुलेशन लैब", "केवल क्लाउड एपीआई", "ऑफ़लाइन मोड बंद"],
            "correct_index": 0,
            "hints_en": [
                "H1: Look directly below the simulation canvas.",
                "H2: You can draw steps with your finger or stylus.",
                "H3: Both the Canvas2D scratchpad and simulation work offline.",
                "H4: Select the built-in offline lab option.",
            ],
            "hints_hi": [
                "H1: सिमुलेशन कैनवास के ठीक नीचे देखें।",
                "H2: आप उंगली या स्टाइलस से चरण लिख सकते हैं।",
                "H3: Canvas2D स्क्रैचपैड और सिमुलेशन दोनों ऑफ़लाइन काम करते हैं।",
                "H4: इन-बिल्ट ऑफ़लाइन लैब विकल्प चुनें।",
            ],
            "m_en": [
                "",
                "Misconception check: Cloud APIs fail in offline rural classrooms.",
                "Misconception check: Offline mode is active and required for student safety.",
            ],
            "m_hi": [
                "",
                "भ्रम जांच: बिना इंटरनेट वाले स्कूलों में क्लाउड एपीआई काम नहीं करता।",
                "भ्रम जांच: छात्र सुरक्षा के लिए ऑफ़लाइन मोड सक्रिय है।",
            ],
        },
    ]
