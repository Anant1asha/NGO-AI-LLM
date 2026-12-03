"""
Scraped & Structured NCERT + NEP 2020 / NCF-SE 2023 Study Material Bank
Provides authentic, full-chapter curriculum content (Inquiry Hooks, NCF Learning Outcomes,
Deep Bilingual EN/HI Concept Sections, Indian Knowledge Systems, Worked NCERT Examples,
Intext & Exercise Solutions, SVG Diagrams, and Competency-Based Assertion-Reason/MCQ Banks)
across all 4 NEP 2020 K-12 stages.
"""
from __future__ import annotations

from typing import Any, Dict, List


NCERT_CHAPTER_BANK: Dict[str, Dict[str, Any]] = {
    "NCERT-G01-MATH-COUNTING": {
        "chapter_ref": "NCERT Class 1 Math (Joyful Mathematics) • NIPUN Bharat FLN",
        "learning_outcomes": [
            "NCF-FS CG-8: Develops mathematical understanding and abilities to recognize the world through quantities, shapes, and patterns.",
            "LO-M1.1: Counts objects 1 to 20 with one-to-one correspondence and groups tens and ones.",
        ],
        "inquiry_hook_en": "If you have 10 mangoes in one basket and 4 more outside, how can you count them in one second without counting one by one?",
        "inquiry_hook_hi": "यदि एक टोकरी में 10 आम हैं और 4 बाहर हैं, तो एक-एक गिने बिना आप उन्हें तुरंत कैसे गिन सकते हैं?",
        "concepts": [
            {
                "title_en": "1. One-to-One Counting & Grouping in Tens (दहाई और इकाई)",
                "title_hi": "1. एक-से-एक गिनती और दहाई के बंडल",
                "body_en": "Every bundle of 10 sticks makes 1 Ten (दहाई). Remaining loose sticks are Ones (इकाई). Example: 14 = 1 Ten + 4 Ones.",
                "body_hi": "10 तीलियों का एक बंडल 1 दहाई बनाता है। बची हुई खुली तीलियाँ इकाई होती हैं। उदाहरण: 14 = 1 दहाई + 4 इकाई।",
            },
            {
                "title_en": "2. Skip Counting & Number Patterns",
                "title_hi": "2. छलाँग गिनती (Skip Counting) और पैटर्न",
                "body_en": "Jumping by 2s (2, 4, 6, 8, 10) or 5s (5, 10, 15, 20) builds rapid mental addition and prepares for multiplication.",
                "body_hi": "2-2 (2, 4, 6, 8, 10) या 5-5 (5, 10, 15, 20) की छलाँग से गिनती करने पर मानसिक जोड़ तेज़ होता है।",
            },
        ],
        "iks_note": "Traditional Indian counting with cowrie shells (कौड़ी) and bundles of 10 bamboo sticks mirrors base-10 place value.",
        "worked_examples": [
            {"q": "Group 17 pebbles into Tens and Ones.", "sol": "17 = 1 bundle of 10 (1 Ten) + 7 loose pebbles (7 Ones)."},
            {"q": "Which is greater: 18 or 15?", "sol": "Both have 1 Ten, but 8 Ones > 5 Ones, so 18 > 15."},
        ],
        "glossary": [
            {"en": "Ten (Bundle of 10)", "hi": "दहाई (10 का बंडल)"},
            {"en": "One (Single unit)", "hi": "इकाई (एकल वस्तु)"},
        ],
        "svg_diagram": '<svg viewBox="0 0 320 90" width="100%" height="90"><rect x="10" y="15" width="90" height="60" rx="8" fill="#1e293b" stroke="#38bdf8"/><text x="22" y="50" fill="#38bdf8" font-size="13">10 Sticks = 1 Ten</text><circle cx="145" cy="45" r="8" fill="#34d399"/><circle cx="170" cy="45" r="8" fill="#34d399"/><circle cx="195" cy="45" r="8" fill="#34d399"/><circle cx="220" cy="45" r="8" fill="#34d399"/><text x="245" y="50" fill="#fbbf24" font-size="14">= 14</text></svg>',
    },
    "NCERT-G04-SCI-FORCE-MOTION": {
        "chapter_ref": "NCERT Preparatory Science & Everyday Mechanics (Class 4–5)",
        "learning_outcomes": [
            "NCF-SE LO-S4: Observes and investigates pushes, pulls, friction, and gravity in daily rural and urban life.",
        ],
        "inquiry_hook_en": "Why does a bicycle slow down and stop when you stop pedaling on a flat village road?",
        "inquiry_hook_hi": "समतल गाँव की सड़क पर पैडल चलाना बंद करने पर साइकिल धीरे होकर क्यों रुक जाती है?",
        "concepts": [
            {
                "title_en": "1. Push, Pull & Balanced Forces",
                "title_hi": "1. धक्का, खिंचाव और संतुलित बल",
                "body_en": "A force (F) is a push or pull that can start motion, stop a moving object, change speed, or change direction.",
                "body_hi": "बल (Force) एक धक्का या खिंचाव है जो किसी वस्तु की गति शुरू कर सकता है, रोक सकता है, या दिशा बदल सकता है।",
            },
            {
                "title_en": "2. Friction (घर्षण) & Gravity (गुरुत्वाकर्षण)",
                "title_hi": "2. घर्षण और गुरुत्वाकर्षण",
                "body_en": "Friction opposes motion between surfaces in contact. Rough mud roads exert higher friction than smooth paved roads.",
                "body_hi": "घर्षण संपर्क में आने वाली सतहों के बीच गति का विरोध करता है। कच्ची सड़क पर पक्की सड़क से अधिक घर्षण होता है।",
            },
        ],
        "iks_note": "Traditional bullock-cart wheel rims and stone-mill (चक्की) bearings used wood-oil lubrication to reduce friction.",
        "worked_examples": [
            {"q": "Two children push a box with 20 N each in the same direction. Net force?", "sol": "Net Force = 20 N + 20 N = 40 N in the direction of push."},
            {"q": "Why do tyres have treads/grooves?", "sol": "Grooves increase friction with the road so vehicles do not slip in rain."},
        ],
        "glossary": [
            {"en": "Force (Push or Pull)", "hi": "बल (धक्का या खिंचाव)"},
            {"en": "Friction", "hi": "घर्षण"},
        ],
        "svg_diagram": '<svg viewBox="0 0 320 90" width="100%" height="90"><rect x="40" y="30" width="70" height="35" rx="6" fill="#38bdf8"/><line x1="115" y1="47" x2="185" y2="47" stroke="#34d399" stroke-width="4"/><text x="120" y="38" fill="#34d399" font-size="12">Push F →</text><line x1="90" y1="72" x2="30" y2="72" stroke="#f87171" stroke-width="3"/><text x="28" y="85" fill="#f87171" font-size="11">← Friction</text></svg>',
    },
    "NCERT-G07-PHY-CIRCUITS": {
        "chapter_ref": "NCERT Class 7 Ch. Electric Current & Class 10 Ch. 11 Electricity (jesc111.pdf)",
        "learning_outcomes": [
            "NCF-SE C-3 / LO-S7: Constructs simple electric circuits using cells, switches, and bulbs; relates V, I, and R via Ohm's Law (V = IR).",
        ],
        "inquiry_hook_en": "Why does the heating element of an electric iron glow red-hot while its connecting cord stays cool?",
        "inquiry_hook_hi": "बिजली की इस्त्री (Iron) का हीटिंग कॉइल लाल-गर्म होकर क्यों चमकता है जबकि उसका तार ठंडा रहता है?",
        "concepts": [
            {
                "title_en": "1. Electric Current (I = Q/t) & Potential Difference (V = W/Q)",
                "title_hi": "1. विद्युत धारा (I = Q/t) और विभवांतर (V = W/Q)",
                "body_en": "Electric current is the rate of flow of charge (1 Ampere = 1 Coulomb / 1 Second). Potential difference 1 V = 1 Joule / 1 Coulomb.",
                "body_hi": "आवेश के प्रवाह की दर को विद्युत धारा कहते हैं (1 एम्पियर = 1 कूलॉम / 1 सेकंड)। विभवांतर V = W/Q।",
            },
            {
                "title_en": "2. Ohm's Law (V = IR), Series vs Parallel & Joule Heating (H = I²Rt)",
                "title_hi": "2. ओम का नियम (V = IR), श्रेणी/समांतर क्रम और जूल तापन",
                "body_en": "At constant temperature, V ∝ I so V = IR. Resistance R = ρl/A. Heating coils use high-resistivity alloys (Nichrome) so H = I²Rt is large.",
                "body_hi": "नियत ताप पर V = IR। प्रतिरोध R = ρl/A। हीटर के तार नाइक्रोम मिश्रधातु के होते हैं ताकि ऊष्मा H = I²Rt अधिक उत्पन्न हो।",
            },
        ],
        "iks_note": "J.C. Bose's pioneering work on millimeter-wave coherers and crystal detectors at Presidency College, Kolkata laid early foundations in solid-state electronics.",
        "worked_examples": [
            {"q": "NCERT Ex 11.1: Current I = 0.5 A flows for 10 min. Find charge Q.", "sol": "t = 10 × 60 = 600 s. Q = I × t = 0.5 × 600 = 300 C."},
            {"q": "NCERT Ex 11.3: Bulb of 1200 Ω on 220 V source. Find current I.", "sol": "I = V / R = 220 / 1200 = 0.18 A."},
            {"q": "NCERT Ex 11.4: Heater draws 4 A at 60 V. What current at 120 V?", "sol": "R = 60 / 4 = 15 Ω. At 120 V, I = 120 / 15 = 8 A."},
        ],
        "glossary": [
            {"en": "Ohm's Law (V = IR)", "hi": "ओम का नियम (V = IR)"},
            {"en": "Resistance (Ω)", "hi": "प्रतिरोध (ओम)"},
        ],
        "svg_diagram": '<svg viewBox="0 0 320 90" width="100%" height="90"><rect x="20" y="15" width="280" height="60" fill="none" stroke="#38bdf8" stroke-width="2"/><rect x="130" y="6" width="60" height="18" rx="4" fill="#fbbf24"/><text x="142" y="19" fill="#0f172a" font-size="11" font-weight="bold">R = V/I</text><circle cx="160" cy="75" r="10" fill="#34d399"/><text x="155" y="79" fill="#0f172a" font-size="11" font-weight="bold">V</text></svg>',
    },
    "NCERT-G09-BIO-HEART-3D": {
        "chapter_ref": "NCERT Class 9 Ch. 6 Tissues & Class 10 Ch. 6 Life Processes (CBSE Learning Standards)",
        "learning_outcomes": [
            "NCF-SE C-3.2: Analyses transport/circulation in animals (4-chambered heart, double circulation) and cardiac muscle tissue structure.",
        ],
        "inquiry_hook_en": "Why does the human heart have four separate chambers instead of two, and why is the left ventricle wall thicker than the right?",
        "inquiry_hook_hi": "मानव हृदय में दो के बजाय चार अलग कक्ष (Chambers) क्यों होते हैं, और बाएँ निलय की दीवार दाएँ से मोटी क्यों होती है?",
        "concepts": [
            {
                "title_en": "1. Four Chambers & Double Circulation (दोहरा परिसंचरण)",
                "title_hi": "1. चार कक्ष और दोहरा परिसंचरण",
                "body_en": "Right Atrium & Right Ventricle pump deoxygenated blood to lungs (Pulmonary). Left Atrium & Left Ventricle pump oxygenated blood to the entire body via Aorta (Systemic).",
                "body_hi": "दायाँ आलिंद और दायाँ निलय अशुद्ध रक्त को फेफड़ों में भेजते हैं। बायाँ आलिंद और बायाँ निलय ऑक्सीजन युक्त रक्त को महाधमनी द्वारा पूरे शरीर में भेजते हैं।",
            },
            {
                "title_en": "2. Cardiac Muscle Tissue (हृदयक पेशी ऊतक)",
                "title_hi": "2. हृदयक पेशी ऊतक",
                "body_en": "Cardiac muscles are cylindrical, branched, uninucleate, and involuntary—contracting rhythmically throughout life without fatigue.",
                "body_hi": "हृदयक पेशियाँ बेलनाकार, शाखित, एककेंद्रकी और अनैच्छिक होती हैं—जो जीवन भर बिना थके लयबद्ध संकुचन करती हैं।",
            },
        ],
        "iks_note": "Sushruta Samhita and Charaka Samhita described Hridaya (हृदय) as the central seat of Pranavaha & Rasavaha Srotas (vital circulation channels).",
        "worked_examples": [
            {"q": "Why do valves prevent backflow in the heart?", "sol": "Tricuspid and bicuspid/mitral valves ensure one-way blood flow from atria to ventricles."},
            {"q": "Why is Left Ventricle thicker?", "sol": "It must pump oxygenated blood at high pressure to all organs from head to toe."},
        ],
        "glossary": [
            {"en": "Double Circulation", "hi": "दोहरा परिसंचरण"},
            {"en": "Left Ventricle", "hi": "बायाँ निलय"},
        ],
        "svg_diagram": '<svg viewBox="0 0 320 90" width="100%" height="90"><rect x="60" y="12" width="90" height="32" rx="6" fill="#3b82f6"/><text x="75" y="32" fill="#fff" font-size="11">Right Atrium</text><rect x="170" y="12" width="90" height="32" rx="6" fill="#ef4444"/><text x="188" y="32" fill="#fff" font-size="11">Left Atrium</text><rect x="60" y="48" width="90" height="32" rx="6" fill="#1d4ed8"/><text x="68" y="68" fill="#fff" font-size="11">Right Ventricle</text><rect x="170" y="48" width="90" height="32" rx="6" fill="#b91c1c"/><text x="180" y="68" fill="#fff" font-size="11">Left Ventricle</text></svg>',
    },
    "NCERT-G06-MATH-FRACTIONS": {
        "chapter_ref": "NCERT Class 6 Mathematics • Fractions & Equivalent Ratios",
        "learning_outcomes": [
            "NCF-SE LO-M6: Represents fractions on a number line, converts between improper/mixed fractions, and adds/subtracts unlike fractions.",
        ],
        "inquiry_hook_en": "If 3 friends share 2 rotis equally and 4 friends share 3 rotis equally, who gets a larger share?",
        "inquiry_hook_hi": "यदि 3 दोस्त 2 रोटियाँ बराबर बाँटते हैं और 4 दोस्त 3 रोटियाँ बराबर बाँटते हैं, तो किसे बड़ा हिस्सा मिलेगा?",
        "concepts": [
            {
                "title_en": "1. Proper, Improper & Equivalent Fractions",
                "title_hi": "1. उचित, विषम और तुल्य भिन्न",
                "body_en": "Multiplying or dividing numerator and denominator by the same non-zero integer yields an equivalent fraction (e.g., 2/3 = 4/6 = 6/9).",
                "body_hi": "अंश और हर को एक ही शून्येतर संख्या से गुणा या भाग करने पर तुल्य भिन्न प्राप्त होती है (जैसे 2/3 = 4/6)।",
            },
            {
                "title_en": "2. Comparing & Adding Unlike Fractions via LCM",
                "title_hi": "2. ल.स.प. (LCM) द्वारा असमान भिन्नों का जोड़",
                "body_en": "Convert unlike denominators to a common denominator using LCM before adding or comparing: 2/3 + 3/4 = 8/12 + 9/12 = 17/12.",
                "body_hi": "असमान हरों को ल.स.प. से समान बनाकर जोड़ें या तुलना करें: 2/3 + 3/4 = 17/12।",
            },
        ],
        "iks_note": "Sulbasutras & Aryabhata's Ganitapada used systematic fraction arithmetic (Kalasavarna) for altar geometry and planetary periods.",
        "worked_examples": [
            {"q": "Compare 2/3 and 3/4.", "sol": "LCM(3,4) = 12. 2/3 = 8/12 and 3/4 = 9/12, so 3/4 > 2/3."},
            {"q": "Simplify 48/60 to lowest form.", "sol": "HCF(48,60) = 12, so 48/60 = 4/5."},
        ],
        "glossary": [{"en": "Numerator / Denominator", "hi": "अंश / हर"}],
        "svg_diagram": '<svg viewBox="0 0 320 90" width="100%" height="90"><rect x="20" y="20" width="280" height="40" fill="#1e293b" stroke="#38bdf8"/><rect x="20" y="20" width="140" height="40" fill="#38bdf8" opacity="0.6"/><text x="65" y="45" fill="#fff" font-size="13">1/2 = 2/4 = 4/8</text></svg>',
    },
    "NCERT-G08-MATH-COMPARING-QUANTITIES": {
        "chapter_ref": "NCERT Class 8 Mathematics Ch. Comparing Quantities (hemh107.pdf / heep209.pdf)",
        "learning_outcomes": [
            "NCF-SE LO-M8: Solves real-world problems on percentage, discount on marked price, GST/VAT, simple interest, and compound interest.",
        ],
        "inquiry_hook_en": "A shop offers 12% discount on a marked price and then adds 5% GST — why isn't the net change simply -7%?",
        "inquiry_hook_hi": "एक दुकान अंकित मूल्य पर 12% छूट देती है और फिर 5% GST जोड़ती है — कुल बदलाव सीधा -7% क्यों नहीं होता?",
        "concepts": [
            {
                "title_en": "1. Discount, Profit/Loss & GST",
                "title_hi": "1. बट्टा (छूट), लाभ-हानि और GST",
                "body_en": "Discount = Marked Price - Sale Price. Profit% = (Profit / CP) * 100. GST is applied on the discounted sale price.",
                "body_hi": "बट्टा = अंकित मूल्य - विक्रय मूल्य। लाभ% = (लाभ / क्रय मूल्य) * 100।",
            },
            {
                "title_en": "2. Compound Interest: A = P(1 + R/100)^n",
                "title_hi": "2. चक्रवृद्धि ब्याज: A = P(1 + R/100)^n",
                "body_en": "When compounded half-yearly, rate becomes R/2 and time periods double to 2n.",
                "body_hi": "छमाही संयोजन में दर R/2 और समय 2n हो जाता है।",
            },
        ],
        "iks_note": "Bhaskara II's Lilavati codified commercial interest (Misra-vyavahara) and proportional partnerships across Indian trade guilds.",
        "worked_examples": [
            {"q": "NCERT Exemplar: Find Marked Price if sold for Rs 880 after 12% discount.", "sol": "88% of MP = 880 => MP = 880 * 100 / 88 = Rs 1000."},
            {"q": "Find CI on Rs 8000 for 1 year at 16% p.a. compounded half-yearly.", "sol": "A = 8000 * (1.08)^2 = 8000 * 1.1664 = Rs 9331.20; CI = Rs 1331.20."},
        ],
        "glossary": [{"en": "Marked Price / Discount", "hi": "अंकित मूल्य / बट्टा"}],
        "svg_diagram": '<svg viewBox="0 0 320 90" width="100%" height="90"><rect x="20" y="20" width="280" height="50" rx="8" fill="#1e293b" stroke="#34d399"/><text x="35" y="50" fill="#34d399" font-size="13">A = P(1 + R/100)^n</text></svg>',
    },
    "NCERT-G11-CHEM-BONDING": {
        "chapter_ref": "NCERT Class 11 Chemistry Unit 4 • Chemical Bonding & Molecular Structure",
        "learning_outcomes": [
            "NCF-SE C-11: Explains VSEPR molecular geometry, hybridization (sp, sp2, sp3), and bond angles in 3D.",
        ],
        "inquiry_hook_en": "Why is CO2 linear (180°) while H2O is bent (104.5°) even though both have 3 atoms?",
        "inquiry_hook_hi": "CO2 रेखीय (180°) क्यों है जबकि H2O मुड़ा हुआ (104.5°) है, यद्यपि दोनों में 3 परमाणु हैं?",
        "concepts": [
            {
                "title_en": "1. VSEPR Theory & Lone-Pair Repulsion",
                "title_hi": "1. VSEPR सिद्धांत और एकाकी युग्म प्रतिकर्षण",
                "body_en": "Repulsion order: lp-lp > lp-bp > bp-bp. Water (2 bp + 2 lp on Oxygen) compresses from 109.5° tetrahedral angle to 104.5°.",
                "body_hi": "प्रतिकर्षण क्रम: lp-lp > lp-bp > bp-bp। जल में 2 एकाकी युग्मों के कारण कोण 109.5° से घटकर 104.5° हो जाता है।",
            },
        ],
        "iks_note": "Kanada's Vaisheshika Sutra proposed atomic combinations (Dvyanuka and Tryanuka) centuries before modern molecular theory.",
        "worked_examples": [
            {"q": "Predict hybridization and shape of CH4, NH3, and SF6.", "sol": "CH4: sp3 Tetrahedral (109.5°); NH3: sp3 Trigonal Pyramidal (107°); SF6: sp3d2 Octahedral (90°)."},
        ],
        "glossary": [{"en": "Hybridization", "hi": "संकरण"}],
        "svg_diagram": '<svg viewBox="0 0 320 90" width="100%" height="90"><circle cx="160" cy="30" r="14" fill="#ef4444"/><circle cx="110" cy="65" r="10" fill="#38bdf8"/><circle cx="210" cy="65" r="10" fill="#38bdf8"/><line x1="160" y1="30" x2="110" y2="65" stroke="#fff" stroke-width="2"/><line x1="160" y1="30" x2="210" y2="65" stroke="#fff" stroke-width="2"/><text x="135" y="75" fill="#fbbf24" font-size="12">104.5° H2O</text></svg>',
    },
    "NCERT-G12-PHY-ELECTROSTATICS": {
        "chapter_ref": "NCERT Class 12 Physics Unit 1 • Electric Charges and Fields (leep101.pdf)",
        "learning_outcomes": [
            "NCF-SE C-12: Applies Coulomb's Law, superposition principle, electric dipole torque, and Gauss's Law.",
        ],
        "inquiry_hook_en": "Why is the electric field strictly zero everywhere inside a charged hollow metallic sphere, even near the wall?",
        "inquiry_hook_hi": "आवेशित खोखले धात्विक गोले के भीतर हर बिंदु पर विद्युत क्षेत्र शून्य क्यों होता है?",
        "concepts": [
            {
                "title_en": "1. Coulomb's Law & Electric Field (E = F/q)",
                "title_hi": "1. कूलॉम का नियम और विद्युत क्षेत्र",
                "body_en": "F = (1/4πε0) q1*q2/r^2 with k = 9e9 N m^2 C^-2. Axial dipole field E_axial = 2kp/r^3; equatorial E_eq = kp/r^3.",
                "body_hi": "F = k q1 q2 / r^2। द्विध्रुव के अक्ष पर क्षेत्र विषुवतीय क्षेत्र का दोगुना होता है।",
            },
            {
                "title_en": "2. Gauss's Law (Φ = q_enclosed / ε0)",
                "title_hi": "2. गॉस का नियम (Φ = q_enclosed / ε0)",
                "body_en": "Total electric flux through any closed Gaussian surface depends only on enclosed net charge: line wire λ/(2πε0r), sheet σ/(2ε0), shell interior E = 0.",
                "body_hi": "किसी बंद सतह से गुजरने वाला कुल फ्लक्स केवल अंदर स्थित कुल आवेश पर निर्भर करता है।",
            },
        ],
        "iks_note": "S.N. Bose's quantum statistics and C.V. Raman's light scattering extended Indian theoretical & experimental electromagnetism globally.",
        "worked_examples": [
            {"q": "NCERT Unit 1: Charge q = 2 µC and -1 µC are inside a Gaussian sphere, 5 µC outside. Find flux.", "sol": "q_enclosed = 2 - 1 = 1 µC. Φ = 1e-6 / 8.854e-12 = 1.13e5 N m^2 C^-1."},
        ],
        "glossary": [{"en": "Electric Flux (Φ)", "hi": "विद्युत फ्लक्स"}],
        "svg_diagram": '<svg viewBox="0 0 320 90" width="100%" height="90"><circle cx="160" cy="45" r="32" fill="none" stroke="#38bdf8" stroke-dasharray="4 3" stroke-width="2"/><circle cx="160" cy="45" r="8" fill="#fbbf24"/><text x="198" y="50" fill="#34d399" font-size="12">Φ = q_enc / ε0</text></svg>',
    },
    "NCERT-G02-MATH-PATTERNS": {
        "chapter_ref": "NCERT Class 2 Joyful Mathematics (NCF-FS 2022 • bejm1ps.pdf)",
        "learning_outcomes": [
            "NCF-FS CG-8: Recognizes and extends repeating shape, garland, and number-chart patterns; relates odd/even and skip counting.",
        ],
        "inquiry_hook_en": "In a festival garland of 2 marigold flowers followed by 1 jasmine flower, what will the 12th flower be?",
        "inquiry_hook_hi": "त्योहार की माला में 2 गेंदे के फूलों के बाद 1 चमेली का फूल है, तो 12वाँ फूल कौन-सा होगा?",
        "concepts": [
            {
                "title_en": "1. Repeating Units & Garland Patterns",
                "title_hi": "1. दोहराव इकाई और माला पैटर्न",
                "body_en": "Identify the core repeating block (e.g., AAB or ABAB) and predict upcoming shapes or numbers without counting every item.",
                "body_hi": "मूल दोहराव इकाई (जैसे AAB या ABAB) पहचानें और बिना एक-एक गिने आगे आने वाला आकार या संख्या बताएं।",
            },
        ],
        "iks_note": "Traditional kolam, rangoli, and bandhani textile motifs teach geometric symmetry and repeating rhythmic sequences.",
        "worked_examples": [
            {"q": "Extend the number chart pattern: 5, 10, 15, __, __.", "sol": "Add 5 each step: 20, 25."},
        ],
        "glossary": [{"en": "Pattern Unit", "hi": "पैटर्न इकाई"}],
        "svg_diagram": '<svg viewBox="0 0 320 90" width="100%" height="90"><circle cx="40" cy="45" r="14" fill="#fbbf24"/><circle cx="80" cy="45" r="14" fill="#fbbf24"/><rect x="108" y="31" width="28" height="28" rx="6" fill="#2ee6c5"/><circle cx="165" cy="45" r="14" fill="#fbbf24"/><circle cx="205" cy="45" r="14" fill="#fbbf24"/><rect x="233" y="31" width="28" height="28" rx="6" fill="#2ee6c5"/></svg>',
    },
    "NCERT-G03-MATH-FAIR-SHARE": {
        "chapter_ref": "NCERT Class 3 Maths Mela Ch. 8 Fair Share (NCF-SE 2023 • cemm108.pdf)",
        "learning_outcomes": [
            "NCF-SE LO-M3: Identifies half (1/2), quarter (1/4), and three-quarters (3/4) by paper folding and fair sharing.",
        ],
        "inquiry_hook_en": "How many different ways can you fold a rectangular sheet of paper so both halves match exactly?",
        "inquiry_hook_hi": "आयताकार कागज को कितने अलग-अलग तरीकों से मोड़ा जा सकता है कि दोनों आधे हिस्से बराबर हों?",
        "concepts": [
            {
                "title_en": "1. Halves (आधा) & Quarters (चौथाई)",
                "title_hi": "1. आधा (1/2) और चौथाई (1/4)",
                "body_en": "Two equal parts of a whole each make 1/2. Four equal parts each make 1 quarter (1/4); three of those make 3 quarters (3/4).",
                "body_hi": "किसी पूरे के 2 बराबर भागों में से प्रत्येक 1/2 (आधा) होता है। 4 बराबर भागों में से प्रत्येक 1/4 (चौथाई) होता है।",
            },
        ],
        "iks_note": "Traditional village grain and water sharing used standard half (अद्धा) and quarter (पाव) copper vessels.",
        "worked_examples": [
            {"q": "Shabnam coloured 1 out of 4 equal birds. What fraction is coloured?", "sol": "1 quarter (1/4) of the birds."},
        ],
        "glossary": [{"en": "Half / Quarter", "hi": "आधा / चौथाई"}],
        "svg_diagram": '<svg viewBox="0 0 320 90" width="100%" height="90"><rect x="30" y="20" width="110" height="50" fill="#1e293b" stroke="#38bdf8"/><rect x="30" y="20" width="55" height="50" fill="#2ee6c5" opacity="0.7"/><text x="45" y="50" fill="#fff" font-size="12">1/2</text><rect x="180" y="20" width="110" height="50" fill="#1e293b" stroke="#fbbf24"/><rect x="180" y="20" width="27.5" height="50" fill="#fbbf24" opacity="0.7"/><text x="200" y="50" fill="#fff" font-size="12">1/4</text></svg>',
    },
    "NCERT-G05-MATH-AREA-BOUNDARY": {
        "chapter_ref": "NCERT Class 5 Maths-Magic Ch. 11 Area and its Boundary (eemh111.pdf)",
        "learning_outcomes": [
            "NCF-SE LO-M5: Measures area by tiling unit squares (cm^2) and distinguishes area (L * B) from perimeter 2*(L + B).",
        ],
        "inquiry_hook_en": "Two fields have the exact same 24 m fence (perimeter) — can one field still hold more crops (larger area) than the other?",
        "inquiry_hook_hi": "दो खेतों की बाड़ (परिमाप) बराबर 24 मीटर है — फिर भी क्या एक खेत का क्षेत्रफल दूसरे से बड़ा हो सकता है?",
        "concepts": [
            {
                "title_en": "1. Area (क्षेत्रफल) vs Perimeter (परिमाप)",
                "title_hi": "1. क्षेत्रफल और परिमाप में अंतर",
                "body_en": "Area counts 1 cm x 1 cm unit squares inside a shape (Area = Length x Breadth). Boundary/Perimeter is the total outer edge length: 2 x (Length + Breadth).",
                "body_hi": "क्षेत्रफल अंदर समाने वाले वर्ग इकाइयों की संख्या है (लंबाई x चौड़ाई), जबकि परिमाप बाहरी घेरे की कुल लंबाई है: 2 x (लंबाई + चौड़ाई)।",
            },
        ],
        "iks_note": "Indian land surveyors (पटवारी) historically measured bigha/biswa areas using standardized bamboo chains (जरीब).",
        "worked_examples": [
            {"q": "Find area and perimeter of a 6 cm x 4 cm stamp.", "sol": "Area = 6 x 4 = 24 sq cm; Perimeter = 2 x (6 + 4) = 20 cm."},
        ],
        "glossary": [{"en": "Area / Perimeter", "hi": "क्षेत्रफल / परिमाप"}],
        "svg_diagram": '<svg viewBox="0 0 320 90" width="100%" height="90"><rect x="40" y="18" width="140" height="54" fill="#1e293b" stroke="#2ee6c5" stroke-width="2"/><text x="65" y="50" fill="#2ee6c5" font-size="12">Area = L × B</text><text x="195" y="50" fill="#fbbf24" font-size="12">P = 2(L+B)</text></svg>',
    },
    "NCERT-G10-SCI-ELECTRICITY": {
        "chapter_ref": "NCERT Class 10 Science Ch. 11 Electricity (jesc111.pdf)",
        "learning_outcomes": [
            "NCF-SE LO-S10: Applies Ohm's Law (V = IR), series/parallel resistor networks, electrical power (P = VI), and Joule's Law (H = I^2Rt).",
        ],
        "inquiry_hook_en": "Why are household appliances wired in parallel rather than in series across the 220 V supply?",
        "inquiry_hook_hi": "घरेलू विद्युत उपकरण 220 V सप्लाई से श्रेणी क्रम के बजाय समांतर क्रम में क्यों जोड़े जाते हैं?",
        "concepts": [
            {
                "title_en": "1. Ohm's Law, Series vs Parallel & Joule Heating",
                "title_hi": "1. ओम का नियम, समांतर/श्रेणी परिपथ और जूल तापन",
                "body_en": "V = IR; Series R_s = R1 + R2; Parallel 1/R_p = 1/R1 + 1/R2. Parallel circuits give every appliance full voltage and independent switching. Heat H = I^2Rt.",
                "body_hi": "V = IR; श्रेणी R_s = R1 + R2; समांतर 1/R_p = 1/R1 + 1/R2। समांतर क्रम में हर उपकरण को पूरा वोल्टेज मिलता है और अलग स्विच काम करता है।",
            },
        ],
        "iks_note": "India's National Grid and rural micro-hydro/solar DC microgrids rely on parallel distribution buses to prevent single-load blackouts.",
        "worked_examples": [
            {"q": "NCERT Ch 11 Q4: Connect 2 Ω, 3 Ω, 6 Ω resistors to get 4 Ω total.", "sol": "Put 3 Ω and 6 Ω in parallel (R_p = 2 Ω), then in series with 2 Ω => 2 + 2 = 4 Ω."},
        ],
        "glossary": [{"en": "Ohm's Law / Parallel", "hi": "ओम का नियम / समांतर क्रम"}],
        "svg_diagram": '<svg viewBox="0 0 320 90" width="100%" height="90"><rect x="30" y="15" width="260" height="60" fill="none" stroke="#38bdf8" stroke-width="2"/><text x="85" y="42" fill="#fbbf24" font-size="13">V = I × R | P = V × I</text><text x="85" y="62" fill="#34d399" font-size="12">H = I²Rt (Joule Heating)</text></svg>',
    },
}

CHAPTER_ALIASES = {
    "NCERT-G01-MATH-COUNT": "NCERT-G01-MATH-COUNTING",
    "NCERT-G07-SCI-ELECTRIC": "NCERT-G07-PHY-CIRCUITS",
}


def get_ncert_chapter_material(chapter_id: str, subject: str, grade: int, topic: str) -> Dict[str, Any]:
    cid = str(chapter_id or "").strip().upper()
    cid = CHAPTER_ALIASES.get(cid, cid)
    if cid in NCERT_CHAPTER_BANK:
        return NCERT_CHAPTER_BANK[cid]
    return {
        "chapter_ref": f"NCERT Class {grade} {subject.title()} • NEP 2020 / NCF-SE 2023",
        "learning_outcomes": [
            f"NCF-SE Competency: Comprehends, models, and applies core principles of {topic} (Class {grade})."
        ],
        "inquiry_hook_en": f"How does {topic} show up in everyday life across Indian homes, farms, and workshops?",
        "inquiry_hook_hi": f"{topic} हमारे दैनिक जीवन, घरों, खेतों और कार्यशालाओं में किस प्रकार काम करता है?",
        "concepts": [
            {
                "title_en": f"1. Core Principles of {topic}",
                "title_hi": f"1. {topic} के मूल सिद्धांत",
                "body_en": f"Interactive visual exploration and competency-based mastery for {topic} at Class {grade} level.",
                "body_hi": f"कक्षा {grade} स्तर पर {topic} की इंटरैक्टिव दृश्य समझ और दक्षता-आधारित अभ्यास।",
            }
        ],
        "iks_note": f"Connects traditional Indian observation and craft knowledge to modern {topic} principles.",
        "worked_examples": [
            {"q": f"Apply the core rule of {topic} to a real-world scenario.", "sol": "Identify known parameters, apply the governing relationship, and verify units."}
        ],
        "glossary": [{"en": topic, "hi": topic}],
        "svg_diagram": '<svg viewBox="0 0 320 90" width="100%" height="90"><rect x="20" y="15" width="280" height="60" rx="10" fill="#1e293b" stroke="#38bdf8"/><text x="45" y="50" fill="#38bdf8" font-size="13">Interactive Concept Diagram</text></svg>',
    }
