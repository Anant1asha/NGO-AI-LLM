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
    "NCERT-G02-MATH-PATTERNS": [
        {
            "id": "Q1-G02-GARLAND",
            "en": "A garland follows the repeating pattern: 2 marigolds, 1 jasmine, 2 marigolds, 1 jasmine. What is the 9th flower?",
            "hi": "एक माला में पैटर्न है: 2 गेंदा, 1 चमेली, 2 गेंदा, 1 चमेली। 9वाँ फूल कौन-सा होगा?",
            "options_en": ["Jasmine (every 3rd flower)", "Marigold", "Rose"],
            "options_hi": ["चमेली (हर तीसरा फूल)", "गेंदा", "गुलाब"],
            "correct_index": 0,
            "hints_en": [
                "H1: Find the repeating block size (2 + 1 = 3 flowers).",
                "H2: List positions 1-3: Marigold, Marigold, Jasmine.",
                "H3: Notice position 3, 6, 9 are multiples of 3.",
                "H4: Step the Pattern simulator to 9 to verify the 9th tile.",
            ],
            "hints_hi": [
                "H1: दोहराने वाले समूह का आकार खोजें (2 + 1 = 3 फूल)।",
                "H2: स्थान 1-3 देखें: गेंदा, गेंदा, चमेली।",
                "H3: स्थान 3, 6, 9 सभी 3 के गुणज हैं।",
                "H4: सिमुलेटर को 9 पर ले जाकर जाँचें।",
            ],
            "m_en": [
                "",
                "Misconception check: Positions 1, 2, 4, 5, 7, 8 are marigolds, while every 3rd position ends the block.",
                "Misconception check: Rose is not part of this marigold-jasmine pattern.",
            ],
            "m_hi": [
                "",
                "भ्रम जांच: 1, 2, 4, 5, 7, 8 स्थान पर गेंदा है, पर हर तीसरा स्थान समूह का अंत है।",
                "भ्रम जांच: इस माला में गुलाब शामिल नहीं है।",
            ],
        },
        {
            "id": "Q2-G02-SKIP5",
            "en": "What is the next number in the skip-counting pattern: 5, 10, 15, 20, __?",
            "hi": "छलाँग गिनती पैटर्न 5, 10, 15, 20, __ में अगली संख्या क्या होगी?",
            "options_en": ["25", "21", "30"],
            "options_hi": ["25", "21", "30"],
            "correct_index": 0,
            "hints_en": [
                "H1: Find the difference between consecutive numbers.",
                "H2: 10 - 5 = 5 and 15 - 10 = 5.",
                "H3: Add 5 to the last number 20.",
                "H4: 20 + 5 gives the next number.",
            ],
            "hints_hi": [
                "H1: लगातार संख्याओं के बीच अंतर देखें।",
                "H2: 10 - 5 = 5 और 15 - 10 = 5 है।",
                "H3: अंतिम संख्या 20 में 5 जोड़ें।",
                "H4: 20 + 5 अगली संख्या देता है।",
            ],
            "m_en": [
                "",
                "Misconception check: Adding 1 ignores the +5 skip-counting rule.",
                "Misconception check: 30 skips over 25 (adds 10 instead of 5).",
            ],
            "m_hi": [
                "",
                "भ्रम जांच: 1 जोड़ने से +5 का नियम छूट जाता है।",
                "भ्रम जांच: 30 तक जाने के लिए 10 जोड़ना होगा, 5 नहीं।",
            ],
        },
    ],
    "NCERT-G03-MATH-FAIR-SHARE": [
        {
            "id": "Q1-G03-QUARTER",
            "en": "A square paper is folded into 4 equal parts and 3 parts are shaded. What fraction is shaded?",
            "hi": "एक वर्गाकार कागज को 4 बराबर भागों में मोड़ा गया और 3 भाग रंगे गए। कितना भाग रंगा गया?",
            "options_en": ["3 quarters (3/4)", "1 quarter (1/4)", "Half (1/2)"],
            "options_hi": ["तीन-चौथाई (3/4)", "एक-चौथाई (1/4)", "आधा (1/2)"],
            "correct_index": 0,
            "hints_en": [
                "H1: Each of the 4 equal parts is 1 quarter (1/4).",
                "H2: Count how many quarters are shaded (3).",
                "H3: Put shaded parts over total equal parts.",
                "H4: Check 3/4 in the Fair Share simulator.",
            ],
            "hints_hi": [
                "H1: 4 बराबर भागों में से हर भाग एक-चौथाई (1/4) है।",
                "H2: रंगे हुए चौथाई भाग गिनें (3)।",
                "H3: रंगे भाग ऊपर और कुल भाग नीचे रखें।",
                "H4: फेयर शेयर सिमुलेटर में 3/4 देखें।",
            ],
            "m_en": [
                "",
                "Misconception check: 1/4 represents the unshaded part, not the 3 shaded parts.",
                "Misconception check: Half equals 2 out of 4 equal parts, not 3.",
            ],
            "m_hi": [
                "",
                "भ्रम जांच: 1/4 बिना रंगा भाग है, 3 रंगे भाग नहीं।",
                "भ्रम जांच: आधा 4 में से 2 भाग होता है, 3 नहीं।",
            ],
        },
        {
            "id": "Q2-G03-HALVES",
            "en": "How many quarters (1/4) together make one whole?",
            "hi": "कितने चौथाई (1/4) भाग मिलकर एक पूरा (1) बनाते हैं?",
            "options_en": ["4 quarters", "2 quarters", "3 quarters"],
            "options_hi": ["4 चौथाई", "2 चौथाई", "3 चौथाई"],
            "correct_index": 0,
            "hints_en": [
                "H1: A quarter comes from dividing a whole into 4 equal shares.",
                "H2: 2 quarters make half (1/2).",
                "H3: Double half to get the whole.",
                "H4: 4 equal parts of 1/4 make 4/4 = 1.",
            ],
            "hints_hi": [
                "H1: चौथाई का अर्थ पूरे को 4 बराबर भागों में बाँटना है।",
                "H2: 2 चौथाई मिलकर आधा (1/2) बनाते हैं।",
                "H3: आधा का दोगुना पूरा होता है।",
                "H4: 4 बराबर भाग मिलकर 4/4 = 1 बनाते हैं।",
            ],
            "m_en": [
                "",
                "Misconception check: 2 quarters equal half (1/2), leaving half empty.",
                "Misconception check: 3 quarters leave 1/4 unshaded.",
            ],
            "m_hi": [
                "",
                "भ्रम जांच: 2 चौथाई केवल आधा होता है।",
                "भ्रम जांच: 3 चौथाई में अभी भी 1/4 बाकी रहता है।",
            ],
        },
    ],
    "NCERT-G05-MATH-AREA-BOUNDARY": [
        {
            "id": "Q1-G05-AREA",
            "en": "A rectangular postage stamp is 6 cm long and 4 cm wide. What is its area?",
            "hi": "एक आयताकार डाक टिकट 6 सेमी लंबा और 4 सेमी चौड़ा है। इसका क्षेत्रफल क्या है?",
            "options_en": ["24 sq cm", "20 cm", "10 sq cm"],
            "options_hi": ["24 वर्ग सेमी", "20 सेमी", "10 वर्ग सेमी"],
            "correct_index": 0,
            "hints_en": [
                "H1: Area counts 1 cm x 1 cm squares inside the rectangle.",
                "H2: There are 4 rows of 6 squares each.",
                "H3: Multiply Length x Breadth.",
                "H4: Adjust the Area & Boundary simulator to see the grid.",
            ],
            "hints_hi": [
                "H1: क्षेत्रफल आयत के भीतर 1 सेमी x 1 सेमी वर्गों की संख्या है।",
                "H2: 6-6 वर्गों की 4 पंक्तियाँ हैं।",
                "H3: लंबाई x चौड़ाई का गुणा करें।",
                "H4: ग्रिड देखने के लिए क्षेत्रफल सिमुलेटर बदलें।",
            ],
            "m_en": [
                "",
                "Misconception check: 20 cm is the perimeter 2*(6+4), not the area.",
                "Misconception check: Adding 6 + 4 gives only half the perimeter, not area.",
            ],
            "m_hi": [
                "",
                "भ्रम जांच: 20 सेमी परिमाप 2*(6+4) है, क्षेत्रफल नहीं।",
                "भ्रम जांच: 6 + 4 जोड़ने से केवल अर्ध-परिमाप मिलता है।",
            ],
        },
        {
            "id": "Q2-G05-PERIM",
            "en": "What is the total boundary (perimeter) around a 6 cm by 4 cm rectangle?",
            "hi": "6 सेमी गुणा 4 सेमी आयत का कुल परिमाप (बाहरी सीमा) कितना होगा?",
            "options_en": ["20 cm", "24 cm", "10 cm"],
            "options_hi": ["20 सेमी", "24 सेमी", "10 सेमी"],
            "correct_index": 0,
            "hints_en": [
                "H1: Walk around all 4 sides of the rectangle.",
                "H2: Two sides are 6 cm and two sides are 4 cm.",
                "H3: Sum 6 + 4 + 6 + 4.",
                "H4: Formula: 2 x (Length + Breadth).",
            ],
            "hints_hi": [
                "H1: आयत की चारों भुजाओं के साथ चलें।",
                "H2: दो भुजाएँ 6 सेमी और दो भुजाएँ 4 सेमी हैं।",
                "H3: 6 + 4 + 6 + 4 जोड़ें।",
                "H4: सूत्र: 2 x (लंबाई + चौड़ाई)।",
            ],
            "m_en": [
                "",
                "Misconception check: 24 is the product (area), not the boundary sum.",
                "Misconception check: 10 cm counts only two sides instead of all four.",
            ],
            "m_hi": [
                "",
                "भ्रम जांच: 24 क्षेत्रफल है, बाहरी सीमा का योग नहीं।",
                "भ्रम जांच: 10 सेमी केवल दो भुजाओं की लंबाई है, चारों की नहीं।",
            ],
        },
    ],
    "NCERT-G10-SCI-ELECTRICITY": [
        {
            "id": "Q1-G10-OHM",
            "en": "A heater coil of resistance 15 Ω is connected to a 120 V source. What current flows through it?",
            "hi": "15 Ω प्रतिरोध की हीटर कॉइल को 120 V स्रोत से जोड़ा गया है। इसमें कितनी धारा बहेगी?",
            "options_en": ["8 A", "1800 A", "0.125 A"],
            "options_hi": ["8 A", "1800 A", "0.125 A"],
            "correct_index": 0,
            "hints_en": [
                "H1: Use Ohm's Law: V = I * R.",
                "H2: Rearrange to solve for current: I = V / R.",
                "H3: Divide 120 V by 15 Ω.",
                "H4: Test V and R in the Ohm's Law simulator.",
            ],
            "hints_hi": [
                "H1: ओम का नियम लगाएं: V = I * R।",
                "H2: धारा के लिए सूत्र बदलें: I = V / R।",
                "H3: 120 V को 15 Ω से भाग दें।",
                "H4: ओम नियम सिमुलेटर में V और R की जाँच करें।",
            ],
            "m_en": [
                "",
                "Misconception check: Multiplying V * R instead of dividing V / R breaks Ohm's Law.",
                "Misconception check: 15 / 120 computes R / V (reciprocal of current).",
            ],
            "m_hi": [
                "",
                "भ्रम जांच: V * R करने से धारा नहीं मिलती; I = V / R होता है।",
                "भ्रम जांच: 15 / 120 करने से 1/I मिलता है, I नहीं।",
            ],
        },
        {
            "id": "Q2-G10-PARALLEL",
            "en": "What is the equivalent resistance when a 3 Ω and a 6 Ω resistor are connected in parallel?",
            "hi": "जब 3 Ω और 6 Ω के प्रतिरोधकों को समांतर क्रम में जोड़ा जाता है, तो तुल्य प्रतिरोध कितना होगा?",
            "options_en": ["2 Ω", "9 Ω", "4.5 Ω"],
            "options_hi": ["2 Ω", "9 Ω", "4.5 Ω"],
            "correct_index": 0,
            "hints_en": [
                "H1: In parallel, 1/R_p = 1/R1 + 1/R2.",
                "H2: Compute 1/3 + 1/6 = 2/6 + 1/6 = 3/6.",
                "H3: Simplify 3/6 to 1/2.",
                "H4: Take the reciprocal of 1/R_p to get R_p.",
            ],
            "hints_hi": [
                "H1: समांतर क्रम में 1/R_p = 1/R1 + 1/R2 होता है।",
                "H2: 1/3 + 1/6 = 2/6 + 1/6 = 3/6 निकालें।",
                "H3: 3/6 को सरल करके 1/2 लिखें।",
                "H4: R_p प्राप्त करने के लिए 1/2 का व्युत्क्रम लें।",
            ],
            "m_en": [
                "",
                "Misconception check: 3 + 6 = 9 Ω is the series sum; parallel resistance is always smaller than the smallest branch.",
                "Misconception check: Taking the arithmetic mean (4.5 Ω) does not apply to parallel branches.",
            ],
            "m_hi": [
                "",
                "भ्रम जांच: 9 Ω श्रेणी क्रम का योग है; समांतर प्रतिरोध हमेशा सबसे छोटे प्रतिरोध से भी कम होता है।",
                "भ्रम जांच: समांतर परिपथ में औसत (4.5 Ω) नहीं लिया जाता।",
            ],
        },
    ],
    "NCERT-G06-SCI-MAGNETS": [
        {
            "id": "Q1-G06-POLES",
            "en": "You bring one end of an unknown metal bar near the North pole of a labeled bar magnet and observe strong repulsion. What can you conclude about the unknown bar?",
            "hi": "जब आप किसी अज्ञात धातु की छड़ के एक सिरे को छड़ चुंबक के उत्तरी ध्रुव के पास लाते हैं और तीव्र प्रतिकर्षण देखते हैं, तो आप क्या निष्कर्ष निकालेंगे?",
            "options_en": [
                "It is a magnet and that end is its North pole",
                "It is a non-magnetic copper bar",
                "It is plain soft iron with no permanent poles",
            ],
            "options_hi": [
                "यह एक चुंबक है और वह सिरा इसका उत्तरी ध्रुव है",
                "यह एक अचुंबकीय तांबे की छड़ है",
                "यह बिना स्थायी ध्रुवों वाला साधारण नर्म लोहा है",
            ],
            "correct_index": 0,
            "hints_en": [
                "H1: Recall how magnets interact with magnetic and non-magnetic materials.",
                "H2: Plain iron is always attracted to either pole, never repelled.",
                "H3: Repulsion occurs only between two like magnetic poles.",
                "H4: Match the repelled end with the North pole brought near it.",
            ],
            "hints_hi": [
                "H1: याद करें कि चुंबक, चुंबकीय और अचुंबकीय पदार्थों से कैसे व्यवहार करता है।",
                "H2: साधारण लोहा हमेशा किसी भी ध्रुव से आकर्षित होता है, प्रतिकर्षित नहीं।",
                "H3: प्रतिकर्षण केवल दो समान चुंबकीय ध्रुवों के बीच ही होता है।",
                "H4: पास लाए गए उत्तरी ध्रुव से प्रतिकर्षित सिरे की पहचान मिलाएं।",
            ],
            "m_en": [
                "",
                "Misconception check: Non-magnetic materials like copper show neither attraction nor repulsion near a magnet.",
                "Misconception check: Plain iron is attracted to both poles; it cannot produce magnetic repulsion.",
            ],
            "m_hi": [
                "",
                "भ्रम जांच: तांबा जैसे अचुंबकीय पदार्थ चुंबक के पास न तो आकर्षित होते हैं और न प्रतिकर्षित।",
                "भ्रम जांच: साधारण लोहा दोनों ध्रुवों से केवल आकर्षित होता है, प्रतिकर्षित नहीं होता।",
            ],
        },
        {
            "id": "Q2-G06-COMPASS",
            "en": "If a bar magnet is accidentally broken into two equal halves, what happens to its magnetic poles?",
            "hi": "यदि एक छड़ चुंबक गलती से दो बराबर भागों में टूट जाए, तो उसके चुंबकीय ध्रुवों का क्या होगा?",
            "options_en": [
                "Each half becomes a complete magnet with both North and South poles",
                "One half keeps only the North pole and the other keeps only the South pole",
                "Both halves lose all magnetism immediately",
            ],
            "options_hi": [
                "प्रत्येक आधा भाग उत्तरी और दक्षिणी दोनों ध्रुवों वाला पूर्ण चुंबक बन जाता है",
                "एक भाग में केवल उत्तरी ध्रुव और दूसरे में केवल दक्षिणी ध्रुव बचता है",
                "दोनों भागों का चुंबकत्व तुरंत समाप्त हो जाता है",
            ],
            "correct_index": 0,
            "hints_en": [
                "H1: Think about whether an isolated single magnetic pole (monopole) can exist in a bar magnet.",
                "H2: Every tiny magnetic domain inside the bar has both a North and a South end.",
                "H3: Breaking the magnet creates new pole faces at the fractured ends.",
                "H4: Check how many poles each resulting piece possesses.",
            ],
            "hints_hi": [
                "H1: सोचें कि क्या किसी छड़ चुंबक में केवल एक अकेला ध्रुव अलग रह सकता है।",
                "H2: चुंबक के भीतर हर सूक्ष्म चुंबकीय कण में उत्तर और दक्षिण दोनों सिरे होते हैं।",
                "H3: चुंबक टूटने पर टूटे हुए सिरों पर नए विपरीत ध्रुव बन जाते हैं।",
                "H4: जाँचें कि प्रत्येक टुकड़े में अब कितने ध्रुव मौजूद हैं।",
            ],
            "m_en": [
                "",
                "Misconception check: Magnetic poles always occur in pairs; an isolated single pole does not form when cutting a magnet.",
                "Misconception check: Breaking a magnet does not demagnetize the domains unless heated or hammered strongly.",
            ],
            "m_hi": [
                "",
                "भ्रम जांच: चुंबकीय ध्रुव हमेशा जोड़े में रहते हैं; काटने पर अकेला ध्रुव नहीं बनता।",
                "भ्रम जांच: केवल टूटने से चुंबकत्व समाप्त नहीं होता, बल्कि नए ध्रुव बन जाते हैं।",
            ],
        },
    ],
    "NCERT-G08-SCI-FORCE-PRESSURE": [
        {
            "id": "Q1-G08-PRESSURE",
            "en": "A wooden block exerts a force of 300 N on a table over a contact area of 0.5 m². What pressure does it apply?",
            "hi": "एक लकड़ी का गुटका मेज़ की 0.5 m² सतह पर 300 N का बल लगाता है। मेज़ पर कितना दाब लगेगा?",
            "options_en": ["600 Pa", "150 Pa", "0.0017 Pa"],
            "options_hi": ["600 Pa", "150 Pa", "0.0017 Pa"],
            "correct_index": 0,
            "hints_en": [
                "H1: Recall the definition of pressure as force acting per unit area.",
                "H2: Write the formula P = F / A with F = 300 N and A = 0.5 m².",
                "H3: Dividing by 0.5 is equivalent to multiplying by 2.",
                "H4: Express the quotient in Pascals (N/m²).",
            ],
            "hints_hi": [
                "H1: प्रति एकांक क्षेत्रफल पर लगने वाले बल के रूप में दाब की परिभाषा याद करें।",
                "H2: सूत्र P = F / A में F = 300 N और A = 0.5 m² रखें।",
                "H3: 0.5 से भाग देना, 2 से गुणा करने के बराबर होता है।",
                "H4: प्राप्त मान को पास्कल (N/m²) में व्यक्त करें।",
            ],
            "m_en": [
                "",
                "Misconception check: Multiplying F * A instead of dividing F / A gives an incorrect smaller value.",
                "Misconception check: Computing A / F inverts the pressure formula.",
            ],
            "m_hi": [
                "",
                "भ्रम जांच: F / A के बजाय F * A करने से गलत मान मिलता है।",
                "भ्रम जांच: A / F करने से दाब का सूत्र उलट जाता है।",
            ],
        },
        {
            "id": "Q2-G08-FORCE",
            "en": "Two friends push a heavy crate from opposite sides: one pushes East with 90 N and the other pushes West with 55 N. What is the net force?",
            "hi": "दो मित्र एक भारी बक्से को विपरीत दिशाओं से धकेलते हैं: एक पूर्व की ओर 90 N और दूसरा पश्चिम की ओर 55 N बल लगाता है। परिणामी बल कितना होगा?",
            "options_en": ["35 N towards East", "145 N towards East", "35 N towards West"],
            "options_hi": ["पूर्व की ओर 35 N", "पूर्व की ओर 145 N", "पश्चिम की ओर 35 N"],
            "correct_index": 0,
            "hints_en": [
                "H1: Check whether the two forces act in the same direction or opposite directions.",
                "H2: Forces in opposite directions partially cancel by subtraction.",
                "H3: Subtract the smaller magnitude from the larger magnitude: 90 - 55.",
                "H4: The net force points in the direction of the stronger push.",
            ],
            "hints_hi": [
                "H1: जाँचें कि दोनों बल एक ही दिशा में हैं या विपरीत दिशाओं में।",
                "H2: विपरीत दिशा के बल घटाव द्वारा एक-दूसरे को आंशिक रूप से निरस्त करते हैं।",
                "H3: बड़े बल में से छोटा बल घटाएं: 90 - 55।",
                "H4: परिणामी बल अधिक शक्तिशाली धक्के की दिशा में कार्य करता है।",
            ],
            "m_en": [
                "",
                "Misconception check: Adding magnitudes (90 + 55) applies only when both forces act in the same direction.",
                "Misconception check: The crate moves toward the larger force, not the smaller one.",
            ],
            "m_hi": [
                "",
                "भ्रम जांच: बलों को जोड़ना (90 + 55) तभी सही होता है जब दोनों एक ही दिशा में लगें।",
                "भ्रम जांच: वस्तु हमेशा बड़े बल की दिशा में ही गति करती है।",
            ],
        },
    ],
    "NCERT-G09-MATH-LINEAR-EQ": [
        {
            "id": "Q1-G09-LINEQ",
            "en": "If the ordered pair (3, 2) is a solution of the linear equation 4x + y = k, what is the value of k?",
            "hi": "यदि क्रमित युग्म (3, 2) रैखिक समीकरण 4x + y = k का एक हल है, तो k का मान क्या होगा?",
            "options_en": ["14", "11", "9"],
            "options_hi": ["14", "11", "9"],
            "correct_index": 0,
            "hints_en": [
                "H1: In an ordered pair (x, y), the first number is x and the second is y.",
                "H2: Substitute x = 3 and y = 2 into 4x + y = k.",
                "H3: Compute 4 * 3 first, then add 2.",
                "H4: Evaluate the resulting sum to find k.",
            ],
            "hints_hi": [
                "H1: क्रमित युग्म (x, y) में पहला मान x और दूसरा मान y होता है।",
                "H2: समीकरण 4x + y = k में x = 3 और y = 2 रखें।",
                "H3: पहले 4 * 3 की गणना करें, फिर उसमें 2 जोड़ें।",
                "H4: प्राप्त योगफल ही k का मान होगा।",
            ],
            "m_en": [
                "",
                "Misconception check: Swapping x and y (4*2 + 3 = 11) reverses the coordinates of the ordered pair.",
                "Misconception check: Adding 4 + 3 + 2 ignores multiplication between coefficient 4 and x.",
            ],
            "m_hi": [
                "",
                "भ्रम जांच: x और y का मान पलटने (4*2 + 3 = 11) से निर्देशांक बदल जाते हैं।",
                "भ्रम जांच: 4 + 3 + 2 जोड़ने से गुणांक 4 और x का गुणा छूट जाता है।",
            ],
        },
        {
            "id": "Q2-G09-AXIS",
            "en": "At what point does the graph of the linear equation 2x + 3y = 6 intersect the x-axis?",
            "hi": "रैखिक समीकरण 2x + 3y = 6 का आलेख x-अक्ष को किस बिंदु पर प्रतिच्छेद करता है?",
            "options_en": ["(3, 0)", "(0, 2)", "(2, 0)"],
            "options_hi": ["(3, 0)", "(0, 2)", "(2, 0)"],
            "correct_index": 0,
            "hints_en": [
                "H1: Every point lying on the x-axis has a specific y-coordinate.",
                "H2: Set y = 0 in the equation 2x + 3y = 6.",
                "H3: Solve 2x = 6 for x.",
                "H4: Write the intersection point as (x, 0).",
            ],
            "hints_hi": [
                "H1: x-अक्ष पर स्थित प्रत्येक बिंदु का y-निर्देशांक एक निश्चित मान होता है।",
                "H2: समीकरण 2x + 3y = 6 में y = 0 रखें।",
                "H3: 2x = 6 को x के लिए हल करें।",
                "H4: प्रतिच्छेद बिंदु को (x, 0) के रूप में लिखें।",
            ],
            "m_en": [
                "",
                "Misconception check: Setting x = 0 finds the y-axis intercept, not the x-axis intercept.",
                "Misconception check: Dividing 6 by 3 uses the y-coefficient instead of the x-coefficient.",
            ],
            "m_hi": [
                "",
                "भ्रम जांच: x = 0 रखने पर y-अक्ष का प्रतिच्छेद बिंदु मिलता है, x-अक्ष का नहीं।",
                "भ्रम जांच: 6 को 3 से भाग देने पर x का गुणांक नहीं, बल्कि y का गुणांक उपयोग होता है।",
            ],
        },
    ],
    "NCERT-G10-MATH-QUADRATICS": [
        {
            "id": "Q1-G10-DISC",
            "en": "For the quadratic equation x² - 6x + 9 = 0, what is the discriminant D = b² - 4ac and the nature of its roots?",
            "hi": "द्विघात समीकरण x² - 6x + 9 = 0 के लिए विविक्तकर D = b² - 4ac और मूलों की प्रकृति क्या होगी?",
            "options_en": [
                "D = 0; two equal real roots",
                "D = 72; two distinct real roots",
                "D = -36; no real roots",
            ],
            "options_hi": [
                "D = 0; दो बराबर वास्तविक मूल",
                "D = 72; दो भिन्न वास्तविक मूल",
                "D = -36; कोई वास्तविक मूल नहीं",
            ],
            "correct_index": 0,
            "hints_en": [
                "H1: Identify a, b, and c by comparing with ax² + bx + c = 0.",
                "H2: Here a = 1, b = -6, and c = 9.",
                "H3: Compute (-6)² - 4(1)(9) carefully with signs.",
                "H4: Recall what D = 0 implies for the roots of a quadratic equation.",
            ],
            "hints_hi": [
                "H1: ax² + bx + c = 0 से तुलना करके a, b और c के मान पहचानें।",
                "H2: यहाँ a = 1, b = -6 और c = 9 है।",
                "H3: चिह्नों का ध्यान रखते हुए (-6)² - 4(1)(9) की गणना करें।",
                "H4: याद करें कि D = 0 होने पर मूलों की प्रकृति कैसी होती है।",
            ],
            "m_en": [
                "",
                "Misconception check: Adding +4ac instead of subtracting -4ac turns 36 - 36 into 72.",
                "Misconception check: Squaring -6 gives +36, not -36.",
            ],
            "m_hi": [
                "",
                "भ्रम जांच: -4ac घटाने के बजाय +4ac जोड़ने पर 36 - 36 के स्थान पर 72 आ जाता है।",
                "भ्रम जांच: (-6) का वर्ग +36 होता है, -36 नहीं।",
            ],
        },
        {
            "id": "Q2-G10-ROOTS",
            "en": "What are the roots of the quadratic equation x² - 7x + 12 = 0?",
            "hi": "द्विघात समीकरण x² - 7x + 12 = 0 के मूल क्या हैं?",
            "options_en": ["3 and 4", "-3 and -4", "2 and 6"],
            "options_hi": ["3 और 4", "-3 और -4", "2 और 6"],
            "correct_index": 0,
            "hints_en": [
                "H1: Find two numbers whose sum is 7 and whose product is 12.",
                "H2: Rewrite -7x as -3x - 4x and factor by grouping.",
                "H3: Express the equation in factored form (x - p)(x - q) = 0.",
                "H4: Set each linear factor equal to zero to solve for x.",
            ],
            "hints_hi": [
                "H1: ऐसी दो संख्याएँ खोजें जिनका योग 7 और गुणनफल 12 हो।",
                "H2: मध्य पद -7x को -3x - 4x में तोड़कर गुणनखंड करें।",
                "H3: समीकरण को (x - p)(x - q) = 0 के रूप में लिखें।",
                "H4: x का मान निकालने के लिए प्रत्येक गुणनखंड को शून्य के बराबर रखें।",
            ],
            "m_en": [
                "",
                "Misconception check: Substituting x = -3 gives 9 + 21 + 12 = 42, not 0; check the signs of the factors.",
                "Misconception check: 2 and 6 multiply to 12, but their sum is 8 rather than 7.",
            ],
            "m_hi": [
                "",
                "भ्रम जांच: x = -3 रखने पर 9 + 21 + 12 = 42 मिलता है, 0 नहीं; गुणनखंडों के चिह्न जाँचें।",
                "भ्रम जांच: 2 और 6 का गुणनफल 12 है, लेकिन उनका योग 8 है, 7 नहीं।",
            ],
        },
    ],
    "NCERT-G11-PHY-KINEMATICS": [
        {
            "id": "Q1-G11-KINEMATICS-RANGE",
            "en": "A projectile is launched at speed u = 20 m/s at θ = 45° (take g = 10 m/s²). What is its horizontal range R?",
            "hi": "एक प्रक्षेप्य को u = 20 m/s की चाल से θ = 45° के कोण पर फेंका जाता है (g = 10 m/s² लें)। इसका क्षैतिज परास R क्या होगा?",
            "options_en": ["40 m", "20 m", "80 m"],
            "options_hi": ["40 m", "20 m", "80 m"],
            "correct_index": 0,
            "numeric_widget": {"enabled": True, "target": 40.0, "tolerance": 0.1},
            "hints_en": [
                "H1: Recall the horizontal range formula for a projectile on level ground.",
                "H2: R = u² sin(2θ) / g, where 2θ = 2 × 45° = 90°.",
                "H3: Since sin(90°) = 1, compute u² / g with u = 20 and g = 10.",
                "H4: Divide 400 by 10 to obtain the range in meters.",
            ],
            "hints_hi": [
                "H1: समतल भूमि पर प्रक्षेप्य के क्षैतिज परास का सूत्र याद करें।",
                "H2: R = u² sin(2θ) / g, जहाँ 2θ = 2 × 45° = 90° है।",
                "H3: चूँकि sin(90°) = 1 है, u = 20 और g = 10 के साथ u² / g निकालें।",
                "H4: मीटर में परास प्राप्त करने के लिए 400 को 10 से भाग दें।",
            ],
            "m_en": [
                "",
                "Misconception check: Remember to square the initial speed u in the range formula R = u² sin(2θ) / g.",
                "Misconception check: Do not multiply by 2 outside sin(2θ); the factor of 2 belongs inside the sine angle.",
            ],
            "m_hi": [
                "",
                "भ्रम जांच: परास सूत्र R = u² sin(2θ) / g में प्रारंभिक चाल u का वर्ग करना न भूलें।",
                "भ्रम जांच: sin(2θ) के बाहर 2 से गुणा न करें; 2 कोण के अंदर होता है।",
            ],
        },
        {
            "id": "Q2-G11-KINEMATICS-1D",
            "en": "A car starts from rest (u = 0) and accelerates uniformly at 4 m/s² for 5 s. What distance s does it cover?",
            "hi": "एक कार विरामावस्था (u = 0) से चलकर 5 s तक 4 m/s² के एकसमान त्वरण से चलती है। वह कितनी दूरी s तय करेगी?",
            "options_en": ["50 m", "20 m", "100 m"],
            "options_hi": ["50 m", "20 m", "100 m"],
            "correct_index": 0,
            "numeric_widget": {"enabled": True, "target": 50.0, "tolerance": 0.1},
            "hints_en": [
                "H1: Use the second equation of motion: s = ut + (1/2)at².",
                "H2: Since the car starts from rest, u = 0, so the ut term vanishes.",
                "H3: Substitute a = 4 m/s² and t = 5 s into (1/2)at².",
                "H4: Compute 0.5 × 4 × 25 to get the total displacement.",
            ],
            "hints_hi": [
                "H1: गति के द्वितीय समीकरण का उपयोग करें: s = ut + (1/2)at²।",
                "H2: कार विरामावस्था से चलती है, इसलिए u = 0 और ut पद शून्य होगा।",
                "H3: (1/2)at² में a = 4 m/s² और t = 5 s रखें।",
                "H4: कुल विस्थापन निकालने के लिए 0.5 × 4 × 25 की गणना करें।",
            ],
            "m_en": [
                "",
                "Misconception check: a × t computes final velocity v, not distance s.",
                "Misconception check: Remember the 1/2 factor in s = ut + (1/2)at².",
            ],
            "m_hi": [
                "",
                "भ्रम जांच: a × t से अंतिम वेग v मिलता है, तय की गई दूरी s नहीं।",
                "भ्रम जांच: सूत्र s = ut + (1/2)at² में 1/2 का गुणांक लगाना न भूलें।",
            ],
        },
    ],
    "NCERT-G11-MATH-TRIGONOMETRY": [
        {
            "id": "Q1-G11-TRIG-RADIAN",
            "en": "On the unit circle, what is the value of cos(60°) + sin(30°)?",
            "hi": "इकाई वृत्त पर cos(60°) + sin(30°) का मान क्या होगा?",
            "options_en": ["1", "0.5", "1.732"],
            "options_hi": ["1", "0.5", "1.732"],
            "correct_index": 0,
            "numeric_widget": {"enabled": True, "target": 1.0, "tolerance": 0.01},
            "hints_en": [
                "H1: Recall the standard unit-circle values at 30° (π/6) and 60° (π/3).",
                "H2: Since 60° and 30° are complementary, cos(60°) equals sin(30°).",
                "H3: Both cos(60°) and sin(30°) equal 1/2 (0.5).",
                "H4: Add 0.5 + 0.5 to obtain the sum.",
            ],
            "hints_hi": [
                "H1: 30° (π/6) और 60° (π/3) पर इकाई वृत्त के मानक मान याद करें।",
                "H2: 60° और 30° पूरक कोण हैं, इसलिए cos(60°) और sin(30°) बराबर होते हैं।",
                "H3: cos(60°) और sin(30°) दोनों का मान 1/2 (0.5) होता है।",
                "H4: योगफल प्राप्त करने के लिए 0.5 + 0.5 जोड़ें।",
            ],
            "m_en": [
                "",
                "Misconception check: 0.5 is only one of the two terms; both terms must be added together.",
                "Misconception check: √3 ≈ 1.732 comes from √3/2 + √3/2 (which applies to sin 60° + cos 30°), not cos 60° + sin 30°.",
            ],
            "m_hi": [
                "",
                "भ्रम जांच: 0.5 केवल एक पद का मान है; दोनों पदों को जोड़ना आवश्यक है।",
                "भ्रम जांच: √3 ≈ 1.732 मान sin 60° + cos 30° से आता है, cos 60° + sin 30° से नहीं।",
            ],
        },
        {
            "id": "Q2-G11-TRIG-IDENTITY",
            "en": "If sin(θ) = 3/5 and θ is in Quadrant II, what is the value of cos(θ)?",
            "hi": "यदि sin(θ) = 3/5 और θ द्वितीय चतुर्थांश में है, तो cos(θ) का मान क्या होगा?",
            "options_en": ["-0.8 (-4/5)", "0.8 (4/5)", "-0.6 (-3/5)"],
            "options_hi": ["-0.8 (-4/5)", "0.8 (4/5)", "-0.6 (-3/5)"],
            "correct_index": 0,
            "numeric_widget": {"enabled": True, "target": -0.8, "tolerance": 0.01},
            "hints_en": [
                "H1: Apply the Pythagorean identity sin²(θ) + cos²(θ) = 1.",
                "H2: Compute cos²(θ) = 1 - (3/5)² = 1 - 9/25 = 16/25.",
                "H3: Take the square root to get magnitude 4/5 = 0.8.",
                "H4: Check the ASTC sign rule for cosine in Quadrant II (x-coordinate is negative).",
            ],
            "hints_hi": [
                "H1: सर्वसमिका sin²(θ) + cos²(θ) = 1 का उपयोग करें।",
                "H2: cos²(θ) = 1 - (3/5)² = 1 - 9/25 = 16/25 निकालें।",
                "H3: वर्गमूल लेने पर परिमाण 4/5 = 0.8 प्राप्त होता है।",
                "H4: द्वितीय चतुर्थांश में cosine का चिह्न जांचें (x-निर्देशांक ऋणात्मक होता है)।",
            ],
            "m_en": [
                "",
                "Misconception check: In Quadrant II, the x-coordinate (cosine) is negative, whereas sine is positive.",
                "Misconception check: 3/5 is |sin(θ)|; use 1 - sin²(θ) to find cos²(θ).",
            ],
            "m_hi": [
                "",
                "भ्रम जांच: द्वितीय चतुर्थांश में केवल sine धनात्मक होता है, cosine ऋणात्मक होता है।",
                "भ्रम जांच: 3/5 तो sin(θ) का मान है; cos(θ) के लिए 1 - sin²(θ) निकालें।",
            ],
        },
    ],
    "NCERT-G12-MATH-CALCULUS": [
        {
            "id": "Q1-G12-CALC-DERIV",
            "en": "What is the derivative dy/dx of y = x³ - 3x evaluated at x = 2?",
            "hi": "x = 2 पर फलन y = x³ - 3x का अवकलज dy/dx क्या होगा?",
            "options_en": ["9", "12", "2"],
            "options_hi": ["9", "12", "2"],
            "correct_index": 0,
            "numeric_widget": {"enabled": True, "target": 9.0, "tolerance": 0.01},
            "hints_en": [
                "H1: Differentiate term-by-term using the power rule d/dx(x^n) = n x^(n-1).",
                "H2: dy/dx = 3x² - 3.",
                "H3: Substitute x = 2 into 3x² - 3.",
                "H4: Compute 3(4) - 3 to find the tangent slope.",
            ],
            "hints_hi": [
                "H1: घात नियम d/dx(xⁿ) = n xⁿ⁻¹ से प्रत्येक पद का अवकलन करें।",
                "H2: dy/dx = 3x² - 3 प्राप्त होता है।",
                "H3: 3x² - 3 में x = 2 रखें।",
                "H4: स्पर्श रेखा की ढाल के लिए 3(4) - 3 की गणना करें।",
            ],
            "m_en": [
                "",
                "Misconception check: Do not drop the derivative of the -3x term, which equals -3.",
                "Misconception check: 2 is the function value y(2), not its derivative dy/dx at x = 2.",
            ],
            "m_hi": [
                "",
                "भ्रम जांच: -3x पद का अवकलज (-3) घटाना न भूलें।",
                "भ्रम जांच: 2 फलन y(2) का मान है, अवकलज dy/dx का नहीं।",
            ],
        },
        {
            "id": "Q2-G12-CALC-INTEG",
            "en": "Evaluate the definite integral ∫₀³ 2x dx.",
            "hi": "निश्चित समाकल ∫₀³ 2x dx का मान ज्ञात करें।",
            "options_en": ["9", "6", "18"],
            "options_hi": ["9", "6", "18"],
            "correct_index": 0,
            "numeric_widget": {"enabled": True, "target": 9.0, "tolerance": 0.01},
            "hints_en": [
                "H1: Find an antiderivative F(x) of f(x) = 2x.",
                "H2: Using ∫ x dx = x²/2, we get F(x) = 2(x²/2) = x².",
                "H3: Apply the Fundamental Theorem of Calculus: F(3) - F(0).",
                "H4: Compute 3² - 0² to find the area under the line.",
            ],
            "hints_hi": [
                "H1: f(x) = 2x का प्रतिअवकलज F(x) ज्ञात करें।",
                "H2: ∫ x dx = x²/2 से F(x) = x² मिलता है।",
                "H3: कलन की मूलभूत प्रमेय लगाएं: F(3) - F(0)।",
                "H4: क्षेत्रफल निकालने के लिए 3² - 0² की गणना करें।",
            ],
            "m_en": [
                "",
                "Misconception check: Evaluating 2x at x = 3 gives the height at the endpoint, not the integral area.",
                "Misconception check: Remember to divide by the new exponent (n+1 = 2) when integrating 2x.",
            ],
            "m_hi": [
                "",
                "भ्रम जांच: x = 3 पर 2x का मान रेखा की ऊँचाई है, समाकल क्षेत्रफल नहीं।",
                "भ्रम जांच: 2x का समाकलन करते समय नई घात 2 से भाग देना न भूलें।",
            ],
        },
    ],
    "NCERT-G12-CS-ALGORITHMS": [
        {
            "id": "Q1-G12-CS-BSEARCH",
            "en": "In a sorted list of 64 elements, what is the maximum number of comparisons Binary Search needs in the worst case (floor(log₂ n) + 1)?",
            "hi": "64 तत्वों की एक क्रमबद्ध सूची में, सबसे खराब स्थिति में बाइनरी सर्च को अधिकतम कितनी तुलनाओं (floor(log₂ n) + 1) की आवश्यकता होती है?",
            "options_en": ["7", "64", "32"],
            "options_hi": ["7", "64", "32"],
            "correct_index": 0,
            "numeric_widget": {"enabled": True, "target": 7.0, "tolerance": 0.01},
            "hints_en": [
                "H1: Binary Search halves the search space after every comparison.",
                "H2: Compute log₂(64) by finding what power of 2 equals 64 (2^k = 64).",
                "H3: Since 2^6 = 64, log₂(64) = 6.",
                "H4: Add 1 for the final single-element check: floor(log₂ 64) + 1.",
            ],
            "hints_hi": [
                "H1: बाइनरी सर्च हर तुलना के बाद खोज क्षेत्र को आधा कर देता है।",
                "H2: 2^k = 64 से log₂(64) का मान ज्ञात करें।",
                "H3: चूँकि 2^6 = 64, इसलिए log₂(64) = 6 है।",
                "H4: अंतिम एकल तत्व की जाँच के लिए 1 जोड़ें: floor(log₂ 64) + 1।",
            ],
            "m_en": [
                "",
                "Misconception check: n comparisons is the worst case for Linear Search, not Binary Search.",
                "Misconception check: n/2 is the average case for Linear Search; Binary Search shrinks the range logarithmically.",
            ],
            "m_hi": [
                "",
                "भ्रम जांच: n तुलनाएँ लीनियर सर्च की सबसे खराब स्थिति है, बाइनरी सर्च की नहीं।",
                "भ्रम जांच: n/2 लीनियर सर्च का औसत है; बाइनरी सर्च लघुगणकीय रूप से घटता है।",
            ],
        },
        {
            "id": "Q2-G12-CS-SORT",
            "en": "How many total pairwise comparisons does Bubble Sort perform in the worst case on an array of n = 5 elements: n(n - 1)/2?",
            "hi": "n = 5 तत्वों की एक सूची पर सबसे खराब स्थिति में बबल सॉर्ट कुल कितनी जोड़ीदार तुलनाएँ करता है: n(n - 1)/2?",
            "options_en": ["10", "25", "5"],
            "options_hi": ["10", "25", "5"],
            "correct_index": 0,
            "numeric_widget": {"enabled": True, "target": 10.0, "tolerance": 0.01},
            "hints_en": [
                "H1: In Pass 1 Bubble Sort makes 4 comparisons, then 3, 2, and 1.",
                "H2: Use the closed-form sum n(n - 1) / 2 with n = 5.",
                "H3: Compute 5 × 4 in the numerator.",
                "H4: Divide by 2 to get the total comparisons.",
            ],
            "hints_hi": [
                "H1: पहले पास में बबल सॉर्ट 4 तुलनाएँ करता है, फिर 3, 2 और 1।",
                "H2: n = 5 के लिए सूत्र n(n - 1) / 2 का उपयोग करें।",
                "H3: अंश में 5 × 4 की गणना करें।",
                "H4: कुल तुलनाएँ प्राप्त करने के लिए 2 से भाग दें।",
            ],
            "m_en": [
                "",
                "Misconception check: n² gives an asymptotic upper bound (Big-O), not the exact count n(n - 1)/2.",
                "Misconception check: n comparisons occur in only a single pass, whereas Bubble Sort needs n - 1 passes.",
            ],
            "m_hi": [
                "",
                "भ्रम जांच: n² केवल बिग-ओ (Big-O) ऊपरी सीमा है, सटीक तुलना संख्या n(n - 1)/2 नहीं।",
                "भ्रम जांच: n तुलनाएँ केवल एक पास में होती हैं, जबकि बबल सॉर्ट को n - 1 पास लगते हैं।",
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
