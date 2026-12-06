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
    "NCERT-G06-SCI-MAGNETS": {
        "chapter_ref": "NCERT Class 6 Science Ch. 10 Fun with Magnets (fesc110.pdf / Curiosity)",
        "learning_outcomes": [
            "NCF-SE LO-S6: Classifies magnetic and non-magnetic materials, identifies North/South poles, and demonstrates attraction, repulsion, and directional alignment.",
        ],
        "inquiry_hook_en": "Why does a freely suspended bar magnet always align itself in the geographic North–South direction, no matter how many times you spin it?",
        "inquiry_hook_hi": "स्वतंत्र रूप से लटकाया गया छड़ चुंबक चाहे जितनी बार घुमाया जाए, हमेशा उत्तर-दक्षिण दिशा में ही क्यों ठहरता है?",
        "concepts": [
            {
                "title_en": "1. Magnetic vs Non-Magnetic Materials & Poles",
                "title_hi": "1. चुंबकीय और अचुंबकीय पदार्थ तथा ध्रुव",
                "body_en": "Materials attracted to a magnet (iron, nickel, cobalt) are magnetic; wood, plastic, and copper are non-magnetic. Magnetic strength is concentrated at the two ends called North (N) and South (S) poles.",
                "body_hi": "जो पदार्थ चुंबक की ओर आकर्षित होते हैं (लोहा, निकल, कोबाल्ट) वे चुंबकीय हैं; लकड़ी, प्लास्टिक और तांबा अचुंबकीय हैं। चुंबक के दोनों सिरों (उत्तरी व दक्षिणी ध्रुव) पर आकर्षण सर्वाधिक होता है।",
            },
            {
                "title_en": "2. Attraction, Repulsion & Magnetic Compass",
                "title_hi": "2. आकर्षण, प्रतिकर्षण और दिक्सूचक (Compass)",
                "body_en": "Opposite poles attract (N–S), while like poles repel (N–N or S–S). Poles always exist in pairs—breaking a magnet yields two smaller magnets, each with N and S poles.",
                "body_hi": "विपरीत ध्रुव आकर्षित करते हैं (N–S) और समान ध्रुव प्रतिकर्षित करते हैं (N–N या S–S)। चुंबक के ध्रुव हमेशा जोड़े में रहते हैं।",
            },
        ],
        "iks_note": "Ancient Indian mariners used the Matsya Yantra (मत्स्य यंत्र)—a magnetized iron fish floating in oil—for ocean navigation across the Indian Ocean.",
        "worked_examples": [
            {"q": "You have an unmarked iron bar and a labeled bar magnet. How can you test if the iron bar is also a magnet?", "sol": "Bring both ends of the iron bar near one pole of the magnet. Repulsion at either end proves the iron bar is a magnet (attraction alone can occur with plain iron)."},
            {"q": "What happens if a bar magnet is broken into 3 pieces?", "sol": "Each of the 3 pieces becomes a complete magnet with its own North and South poles (6 poles total)."},
        ],
        "glossary": [
            {"en": "Magnetic Poles (N / S)", "hi": "चुंबकीय ध्रुव (उत्तर / दक्षिण)"},
            {"en": "Repulsion (Test of Magnetism)", "hi": "प्रतिकर्षण (चुंबकत्व की कसौटी)"},
        ],
        "svg_diagram": '<svg viewBox="0 0 320 90" width="100%" height="90"><rect x="40" y="28" width="110" height="34" fill="#ef4444" stroke="#fff" stroke-width="1.5"/><rect x="150" y="28" width="110" height="34" fill="#3b82f6" stroke="#fff" stroke-width="1.5"/><text x="85" y="50" fill="#fff" font-size="14" font-weight="bold">N</text><text x="200" y="50" fill="#fff" font-size="14" font-weight="bold">S</text><text x="88" y="80" fill="#34d399" font-size="11">Like poles repel • Unlike attract</text></svg>',
    },
    "NCERT-G08-SCI-FORCE-PRESSURE": {
        "chapter_ref": "NCERT Class 8 Science Ch. 8 Force and Pressure (hesc108.pdf)",
        "learning_outcomes": [
            "NCF-SE LO-S8: Distinguishes contact and non-contact forces, computes net force, and relates Pressure = Force / Area (P = F/A) to fluids and atmosphere.",
        ],
        "inquiry_hook_en": "Why is it much easier to cut a vegetable with a sharp knife edge than with a blunt edge using the exact same hand force?",
        "inquiry_hook_hi": "समान बल लगाने पर भी कुंद चाकू की तुलना में तेज धार वाले चाकू से सब्जी काटना इतना आसान क्यों होता है?",
        "concepts": [
            {
                "title_en": "1. Contact & Non-Contact Forces and Net Force",
                "title_hi": "1. संपर्क और असंपर्क बल तथा परिणामी बल",
                "body_en": "Muscular force and friction require contact; electrostatic, magnetic, and gravitational forces act at a distance. Forces in the same direction add (F1 + F2); opposite forces subtract (|F1 - F2|).",
                "body_hi": "पेशीय बल और घर्षण संपर्क बल हैं; स्थिरवैद्युत, चुंबकीय और गुरुत्वाकर्षण असंपर्क बल हैं। एक ही दिशा के बल जुड़ते हैं और विपरीत बल घटते हैं।",
            },
            {
                "title_en": "2. Pressure (P = F / A) & Fluid/Atmospheric Pressure",
                "title_hi": "2. दाब (P = F / A) और द्रव/वायुमंडलीय दाब",
                "body_en": "Pressure is force per unit area (SI unit: Pascal, N/m^2). Reducing contact area increases pressure for the same force. Liquids exert equal pressure at the same depth.",
                "body_hi": "प्रति एकांक क्षेत्रफल पर लगने वाले बल को दाब कहते हैं (SI मात्रक: पास्कल, N/m²)। क्षेत्रफल कम करने पर समान बल से दाब बढ़ता है।",
            },
        ],
        "iks_note": "Traditional Indian stepwells (बावड़ी) and earthen dams engineered wider stone bases at greater depths to withstand increasing hydrostatic water pressure.",
        "worked_examples": [
            {"q": "A force of 200 N acts on an area of 0.5 m^2. Calculate the pressure.", "sol": "P = F / A = 200 N / 0.5 m^2 = 400 Pa."},
            {"q": "Two teams pull a rope with 450 N east and 380 N west. Find the net force.", "sol": "Net force = 450 - 380 = 70 N toward east."},
        ],
        "glossary": [
            {"en": "Pressure (P = F/A, Pascal)", "hi": "दाब (P = F/A, पास्कल)"},
            {"en": "Non-Contact Force", "hi": "असंपर्क बल"},
        ],
        "svg_diagram": '<svg viewBox="0 0 320 90" width="100%" height="90"><rect x="30" y="55" width="260" height="16" rx="4" fill="#334155"/><rect x="120" y="25" width="80" height="30" rx="4" fill="#38bdf8"/><line x1="160" y1="4" x2="160" y2="23" stroke="#fbbf24" stroke-width="3"/><text x="172" y="18" fill="#fbbf24" font-size="11">Force F</text><text x="108" y="84" fill="#34d399" font-size="11">P = F / Area (Smaller A → Higher P)</text></svg>',
    },
    "NCERT-G09-MATH-LINEAR-EQ": {
        "chapter_ref": "NCERT Class 9 Mathematics Ch. 4 Linear Equations in Two Variables (iemh104.pdf)",
        "learning_outcomes": [
            "NCF-SE LO-M9: Expresses linear equations in standard form ax + by + c = 0, finds ordered-pair solutions, and graphs straight lines on the Cartesian plane.",
        ],
        "inquiry_hook_en": "If a notebook costs twice as much as a pen and together they cost Rs 30, why are there infinitely many (x, y) pairs for x + y = 30, yet a unique solution with the second condition?",
        "inquiry_hook_hi": "यदि एक कॉपी की कीमत पेन से दोगुनी है, तो x + y = 30 के अनंत हल क्यों होते हैं जबकि दूसरी शर्त जुड़ने पर एक अद्वितीय हल मिलता है?",
        "concepts": [
            {
                "title_en": "1. Standard Form ax + by + c = 0 & Infinitely Many Solutions",
                "title_hi": "1. मानक रूप ax + by + c = 0 और अनंत हल",
                "body_en": "Any equation of the form ax + by + c = 0 (where a, b are not both zero) represents a straight line and has infinitely many ordered-pair solutions (x, y).",
                "body_hi": "ax + by + c = 0 (जहाँ a और b दोनों एक साथ शून्य न हों) एक सरल रेखा को दर्शाता है और इसके अपरिमित रूप से अनेक हल (x, y) होते हैं।",
            },
            {
                "title_en": "2. Intercepts & Lines Parallel to Axes",
                "title_hi": "2. अक्षों पर अंतःखंड और समांतर रेखाएँ",
                "body_en": "x = k is parallel to the y-axis; y = k is parallel to the x-axis. Setting y = 0 gives the x-intercept, and setting x = 0 gives the y-intercept.",
                "body_hi": "x = k, y-अक्ष के समांतर रेखा है और y = k, x-अक्ष के समांतर। y = 0 रखने पर x-अंतःखंड और x = 0 रखने पर y-अंतःखंड मिलता है।",
            },
        ],
        "iks_note": "Aryabhata (Aryabhatiya, 499 CE) and Brahmagupta developed Kuttaka (कुट्टक), an algorithmic method for solving linear Diophantine equations ax + by = c.",
        "worked_examples": [
            {"q": "Write 2x = 3y - 5 in standard form ax + by + c = 0 and state a, b, c.", "sol": "2x - 3y + 5 = 0, so a = 2, b = -3, c = 5."},
            {"q": "If (2, 1) is a solution of 2x + 3y = k, find k.", "sol": "Substitute x = 2, y = 1: k = 2(2) + 3(1) = 4 + 3 = 7."},
        ],
        "glossary": [
            {"en": "Linear Equation (ax + by + c = 0)", "hi": "दो चरों वाला रैखिक समीकरण"},
            {"en": "Ordered Pair Solution (x, y)", "hi": "क्रमित युग्म हल (x, y)"},
        ],
        "svg_diagram": '<svg viewBox="0 0 320 90" width="100%" height="90"><line x1="30" y1="75" x2="290" y2="75" stroke="#64748b" stroke-width="1.5"/><line x1="70" y1="10" x2="70" y2="85" stroke="#64748b" stroke-width="1.5"/><line x1="50" y1="80" x2="230" y2="15" stroke="#38bdf8" stroke-width="2.5"/><circle cx="70" cy="73" r="4" fill="#fbbf24"/><circle cx="155" cy="42" r="4" fill="#34d399"/><text x="175" y="34" fill="#38bdf8" font-size="11">ax + by + c = 0</text></svg>',
    },
    "NCERT-G10-MATH-QUADRATICS": {
        "chapter_ref": "NCERT Class 10 Mathematics Ch. 4 Quadratic Equations (jemh104.pdf)",
        "learning_outcomes": [
            "NCF-SE LO-M10: Solves ax^2 + bx + c = 0 by factorization and the quadratic formula, and determines nature of roots using discriminant D = b^2 - 4ac.",
        ],
        "inquiry_hook_en": "A rectangular prayer hall of area 300 m^2 has length 1 m more than twice its breadth — how does a degree-2 equation give the exact dimensions?",
        "inquiry_hook_hi": "300 m² क्षेत्रफल वाले एक आयताकार हॉल की लंबाई चौड़ाई के दोगुने से 1 m अधिक है — द्विघात समीकरण से इसकी सटीक भुजाएँ कैसे निकलती हैं?",
        "concepts": [
            {
                "title_en": "1. Standard Form & Quadratic Formula (Sridharacharya)",
                "title_hi": "1. मानक रूप और द्विघात सूत्र (श्रीधराचार्य सूत्र)",
                "body_en": "A quadratic equation ax^2 + bx + c = 0 (a != 0) has roots x = (-b ± sqrt(b^2 - 4ac)) / (2a), or can be solved by splitting the middle term.",
                "body_hi": "द्विघात समीकरण ax² + bx + c = 0 (a ≠ 0) के मूल x = (-b ± √(b² - 4ac)) / (2a) होते हैं, या मध्य पद विभक्त करके हल किए जाते हैं।",
            },
            {
                "title_en": "2. Discriminant (D = b^2 - 4ac) & Nature of Roots",
                "title_hi": "2. विविक्तकर (D = b² - 4ac) और मूलों की प्रकृति",
                "body_en": "If D > 0: two distinct real roots; if D = 0: two equal real roots (-b/2a); if D < 0: no real roots.",
                "body_hi": "यदि D > 0: दो भिन्न वास्तविक मूल; यदि D = 0: दो बराबर वास्तविक मूल; यदि D < 0: कोई वास्तविक मूल नहीं।",
            },
        ],
        "iks_note": "Sridharacharya (c. 870 CE) derived the general quadratic formula in Patiganita by multiplying by 4a and completing the square—celebrated in India as Sridharacharya's Rule.",
        "worked_examples": [
            {"q": "Find the roots of x^2 - 5x + 6 = 0 by factorization.", "sol": "(x - 2)(x - 3) = 0 => x = 2 or x = 3."},
            {"q": "Find the discriminant of 2x^2 - 4x + 3 = 0 and state the nature of roots.", "sol": "D = (-4)^2 - 4(2)(3) = 16 - 24 = -8 < 0, so no real roots."},
        ],
        "glossary": [
            {"en": "Discriminant (D = b^2 - 4ac)", "hi": "विविक्तकर (D = b² - 4ac)"},
            {"en": "Quadratic Formula", "hi": "द्विघात सूत्र"},
        ],
        "svg_diagram": '<svg viewBox="0 0 320 90" width="100%" height="90"><line x1="30" y1="68" x2="290" y2="68" stroke="#64748b" stroke-width="1.5"/><path d="M 80 15 Q 160 110 240 15" fill="none" stroke="#38bdf8" stroke-width="2.5"/><circle cx="114" cy="68" r="4" fill="#34d399"/><circle cx="206" cy="68" r="4" fill="#34d399"/><text x="115" y="25" fill="#fbbf24" font-size="11">D = b² - 4ac</text></svg>',
    },
    "NCERT-G11-PHY-KINEMATICS": {
        "chapter_ref": "NCERT Class 11 Physics Ch. 2 & 3 • Motion in a Straight Line & Projectile Kinematics",
        "learning_outcomes": [
            "NCF-SE C-11.1: Derives and applies kinematic equations (v = u + at, s = ut + 1/2 at^2, v^2 = u^2 + 2as) and analyzes 2D projectile trajectories.",
            "LO-P11.2: Resolves initial velocity into horizontal (u cos θ) and vertical (u sin θ) components to compute time of flight, max height, and range.",
        ],
        "inquiry_hook_en": "Why does a cricket ball thrown at 45° travel farther horizontally than one thrown at 30° or 75° with the exact same speed?",
        "inquiry_hook_hi": "समान गति से फेंकी गई क्रिकेट की गेंद 30° या 75° की तुलना में 45° के कोण पर सबसे अधिक क्षैतिज दूरी क्यों तय करती है?",
        "concepts": [
            {
                "title_en": "1. Uniformly Accelerated Motion in 1D (एकसमान त्वरित गति)",
                "title_hi": "1. सरल रेखा में एकसमान त्वरित गति",
                "body_en": "Velocity is the rate of change of displacement; acceleration is the rate of change of velocity. For constant acceleration a: v = u + at, s = ut + (1/2)at^2, and v^2 - u^2 = 2as.",
                "body_hi": "विस्थापन के परिवर्तन की दर वेग है और वेग के परिवर्तन की दर त्वरण है। नियत त्वरण a के लिए: v = u + at, s = ut + (1/2)at² तथा v² - u² = 2as।",
            },
            {
                "title_en": "2. Projectile Motion & Parabolic Trajectory (प्रक्षेप्य गति)",
                "title_hi": "2. प्रक्षेप्य गति और परवलयाकार पथ",
                "body_en": "Horizontal velocity u_x = u cos(θ) stays constant while vertical motion experiences g = 9.8 m/s^2 downward. Time of flight T = 2u sin(θ)/g, max height H = u^2 sin^2(θ)/(2g), and range R = u^2 sin(2θ)/g (maximum at θ = 45°).",
                "body_hi": "क्षैतिज वेग u cos(θ) नियत रहता है जबकि ऊर्ध्वाधर गति पर नीचे की ओर गुरुत्वीय त्वरण g कार्य करता है। परास R = u² sin(2θ)/g, जो θ = 45° पर अधिकतम होता है।",
            },
        ],
        "iks_note": "Bhaskara II in Siddhanta Shiromani (1150 CE) analyzed instantaneous velocity (tatkalika-gati) of celestial bodies, anticipating differential kinematics.",
        "worked_examples": [
            {"q": "A car accelerates uniformly from rest (u = 0) at 4 m/s^2 for 5 s. Find final velocity v and distance s.", "sol": "v = 0 + 4(5) = 20 m/s; s = 0 + 0.5(4)(5^2) = 50 m."},
            {"q": "A ball is projected at u = 20 m/s at θ = 30° (take g = 10 m/s^2). Find max height H and time of flight T.", "sol": "u_y = 20 sin(30°) = 10 m/s. T = 2(10)/10 = 2 s; H = 10^2 / (2*10) = 5 m."},
        ],
        "glossary": [
            {"en": "Velocity / Acceleration", "hi": "वेग / त्वरण"},
            {"en": "Projectile Range (R)", "hi": "प्रक्षेप्य परास (R)"},
        ],
        "lle_vocab": {
            "velocity": ["वेग", "वेलॉसिटी", "concept"],
            "acceleration": ["त्वरण", "एक्सेलरेशन", "concept"],
            "displacement": ["विस्थापन", "डिस्प्लेसमेंट", "concept"],
            "projectile": ["प्रक्षेप्य", "प्रोजेक्टाइल", "concept"],
            "trajectory": ["प्रक्षेप पथ", "ट्रैजेक्टरी", "concept"],
            "vector": ["सदिश", "वेक्टर", "concept"],
            "range": ["परास", "रेंज", "concept"],
            "gravity": ["गुरुत्वाकर्षण", "ग्रैविटी", "concept"],
        },
        "sim_params": {
            "slider_label_en": "Launch Angle θ (°)",
            "slider_label_hi": "प्रक्षेपण कोण θ (°)",
            "min": 10,
            "max": 85,
            "default": 45,
            "step": 1,
            "unit": "deg",
            "variables": {"u_mps": 20.0, "g_mps2": 9.8},
            "formula_en": "R = u^2 * sin(2θ) / g",
            "formula_hi": "R = u² * sin(2θ) / g",
        },
        "svg_diagram": '<svg viewBox="0 0 320 90" width="100%" height="90"><line x1="20" y1="76" x2="300" y2="76" stroke="#64748b" stroke-width="1.5"/><path d="M 35 76 Q 160 -10 285 76" fill="none" stroke="#38bdf8" stroke-width="2.5"/><line x1="35" y1="76" x2="90" y2="38" stroke="#fbbf24" stroke-width="2"/><circle cx="160" cy="33" r="4" fill="#34d399"/><text x="170" y="30" fill="#34d399" font-size="11">H_max</text><text x="125" y="88" fill="#fbbf24" font-size="11">Range R = u²sin(2θ)/g</text></svg>',
    },
    "NCERT-G11-MATH-TRIGONOMETRY": {
        "chapter_ref": "NCERT Class 11 Mathematics Ch. 3 • Trigonometric Functions & Unit Circle",
        "learning_outcomes": [
            "NCF-SE M-11.3: Converts between degree and radian measures and evaluates trigonometric ratios on the unit circle across all four quadrants.",
            "LO-M11.4: Proves and applies sum/difference and double-angle identities such as sin(A+B), cos(2x), and sin^2(x) + cos^2(x) = 1.",
        ],
        "inquiry_hook_en": "How can the exact same unit circle define sine and cosine for 150°, 270°, or even 750° where no right-angled triangle can have such an interior angle?",
        "inquiry_hook_hi": "एक ही इकाई वृत्त 150°, 270° या 750° जैसे कोणों के लिए भी sine और cosine कैसे परिभाषित कर सकता है, जबकि किसी समकोण त्रिभुज में ऐसे कोण संभव नहीं हैं?",
        "concepts": [
            {
                "title_en": "1. Radian Measure & Unit Circle Coordinates (cos θ, sin θ)",
                "title_hi": "1. रेडियन माप और इकाई वृत्त निर्देशांक (cos θ, sin θ)",
                "body_en": "One full revolution is 2π radians = 360°, so π rad = 180°. On the unit circle (r = 1), any point at angle θ has coordinates (x, y) = (cos θ, sin θ), giving cos^2 θ + sin^2 θ = 1.",
                "body_hi": "एक पूर्ण चक्कर 2π रेडियन = 360° होता है, अर्थात् π रेडियन = 180°। इकाई वृत्त (r = 1) पर कोण θ के बिंदु के निर्देशांक (cos θ, sin θ) होते हैं।",
            },
            {
                "title_en": "2. Quadrant Signs (ASTC) & Compound Angle Identities",
                "title_hi": "2. चतुर्थांश चिह्न (ASTC) और संयुक्त कोण सर्वसमिकाएँ",
                "body_en": "Quadrant I: All positive; II: sin/csc positive; III: tan/cot positive; IV: cos/sec positive. Key identities: sin(A ± B) = sin A cos B ± cos A sin B and cos(2θ) = cos^2 θ - sin^2 θ.",
                "body_hi": "प्रथम चतुर्थांश में सभी धनात्मक; द्वितीय में sin, तृतीय में tan, चतुर्थ में cos धनात्मक होता है। मुख्य सूत्र: cos(2θ) = cos²θ - sin²θ।",
            },
        ],
        "iks_note": "Aryabhata (Aryabhatiya, 499 CE) introduced half-chord Jya (ज्या -> sine) and Kojya (कोज्या -> cosine) tables; Madhava of Sangamagrama (c. 1400 CE) discovered infinite power series for sin θ and cos θ.",
        "worked_examples": [
            {"q": "Convert 135° into radians.", "sol": "135° × (π / 180°) = 3π / 4 radians."},
            {"q": "If sin θ = 3/5 and θ lies in Quadrant II, find cos θ.", "sol": "cos^2 θ = 1 - (3/5)^2 = 16/25. In Quadrant II cos θ < 0, so cos θ = -4/5 = -0.8."},
        ],
        "glossary": [
            {"en": "Radian (π rad = 180°)", "hi": "रेडियन (π rad = 180°)"},
            {"en": "Unit Circle (cos θ, sin θ)", "hi": "इकाई वृत्त (cos θ, sin θ)"},
        ],
        "lle_vocab": {
            "radian": ["रेडियन", "रेडियन", "concept"],
            "sine": ["ज्या (साइन)", "साइन", "concept"],
            "cosine": ["कोज्या (कोसाइन)", "कोसाइन", "concept"],
            "tangent": ["स्पर्शज्या (टैंजेंट)", "टैंजेंट", "concept"],
            "quadrant": ["चतुर्थांश", "क्वाड्रेंट", "concept"],
            "periodic": ["आवर्ती", "पीरियॉडिक", "concept"],
            "amplitude": ["आयाम", "ऐम्प्लिट्यूड", "concept"],
            "identity": ["सर्वसमिका", "आइडेंटिटी", "concept"],
        },
        "sim_params": {
            "slider_label_en": "Unit Circle Angle θ (°)",
            "slider_label_hi": "इकाई वृत्त कोण θ (°)",
            "min": 0,
            "max": 360,
            "default": 45,
            "step": 5,
            "unit": "deg",
            "variables": {"radius": 1.0},
            "formula_en": "x = cos(θ), y = sin(θ), x^2 + y^2 = 1",
            "formula_hi": "x = cos(θ), y = sin(θ), x² + y² = 1",
        },
        "svg_diagram": '<svg viewBox="0 0 320 90" width="100%" height="90"><circle cx="95" cy="45" r="34" fill="none" stroke="#38bdf8" stroke-width="2"/><line x1="50" y1="45" x2="140" y2="45" stroke="#64748b" stroke-width="1"/><line x1="95" y1="5" x2="95" y2="85" stroke="#64748b" stroke-width="1"/><line x1="95" y1="45" x2="120" y2="21" stroke="#fbbf24" stroke-width="2"/><circle cx="120" cy="21" r="4" fill="#34d399"/><text x="155" y="38" fill="#34d399" font-size="11">(cos θ, sin θ)</text><text x="155" y="58" fill="#fbbf24" font-size="11">sin²θ + cos²θ = 1</text></svg>',
    },
    "NCERT-G12-MATH-CALCULUS": {
        "chapter_ref": "NCERT Class 12 Mathematics Ch. 5, 6 & 7 • Derivatives & Integrals",
        "learning_outcomes": [
            "NCF-SE M-12.5: Computes derivatives using power, product, quotient, and chain rules to find tangent slopes and local extrema.",
            "LO-M12.7: Evaluates indefinite and definite integrals using substitution and the Fundamental Theorem of Calculus.",
        ],
        "inquiry_hook_en": "How are finding the exact speed of a rocket at one instant (derivative) and finding the total distance it traveled (integral) exact inverse operations of each other?",
        "inquiry_hook_hi": "किसी एक क्षण पर रॉकेट की सटीक गति (अवकलज) निकालना और उसके द्वारा तय की गई कुल दूरी (समाकल) निकालना एक-दूसरे की विपरीत प्रक्रियाएँ कैसे हैं?",
        "concepts": [
            {
                "title_en": "1. Differentiation & Rate of Change (अवकलन)",
                "title_hi": "1. अवकलन और परिवर्तन की दर",
                "body_en": "The derivative f'(x) = lim(h->0) [f(x+h) - f(x)] / h gives the instantaneous slope of the tangent line. Power rule: d/dx(x^n) = n x^(n-1); d/dx(sin x) = cos x; d/dx(e^x) = e^x.",
                "body_hi": "अवकलज f'(x) वक्र की स्पर्श रेखा की ढाल बताता है। घात नियम: d/dx(xⁿ) = n xⁿ⁻¹; d/dx(sin x) = cos x।",
            },
            {
                "title_en": "2. Integration & Fundamental Theorem of Calculus (समाकलन)",
                "title_hi": "2. समाकलन और कलन की मूलभूत प्रमेय",
                "body_en": "Integration reverses differentiation: ∫ x^n dx = x^(n+1)/(n+1) + C (n != -1). The definite integral ∫_a^b f(x) dx = F(b) - F(a) computes the signed area under y = f(x) from x = a to x = b.",
                "body_hi": "समाकलन अवकलन की विपरीत प्रक्रिया है: ∫ xⁿ dx = xⁿ⁺¹/(n+1) + C। निश्चित समाकल ∫_a^b f(x) dx वक्र के नीचे का क्षेत्रफल देता है।",
            },
        ],
        "iks_note": "Kerala School mathematicians Madhava, Nilakantha Somayaji, and Jyeshthadeva (Yuktibhasha, 1530 CE) proved term-by-term integration and series expansions for π/4 and trigonometric functions.",
        "worked_examples": [
            {"q": "Find the slope of the tangent to y = x^3 - 3x at x = 2.", "sol": "dy/dx = 3x^2 - 3. At x = 2, slope = 3(4) - 3 = 9."},
            {"q": "Evaluate the definite integral ∫_0^3 2x dx.", "sol": "Antiderivative is x^2. Evaluating from 0 to 3 gives 3^2 - 0^2 = 9."},
        ],
        "glossary": [
            {"en": "Derivative (Tangent Slope)", "hi": "अवकलज (स्पर्श रेखा की ढाल)"},
            {"en": "Definite Integral (Area)", "hi": "निश्चित समाकल (क्षेत्रफल)"},
        ],
        "lle_vocab": {
            "derivative": ["अवकलज", "डेरिवेटिव", "concept"],
            "integral": ["समाकल", "इंटीग्रल", "concept"],
            "tangent": ["स्पर्श रेखा", "टैंजेंट", "concept"],
            "slope": ["ढाल / प्रवणता", "स्लोप", "concept"],
            "limit": ["सीमा", "लिमिट", "concept"],
            "continuous": ["सतत", "कंटीन्यूअस", "concept"],
            "antiderivative": ["प्रतिअवकलज", "ऐंटीडेरिवेटिव", "concept"],
            "area": ["क्षेत्रफल", "एरिया", "concept"],
        },
        "sim_params": {
            "slider_label_en": "Upper Bound / Point x",
            "slider_label_hi": "ऊपरी सीमा / बिंदु x",
            "min": 1,
            "max": 10,
            "default": 3,
            "step": 1,
            "unit": "units",
            "variables": {"coeff": 1.0, "power": 2},
            "formula_en": "d/dx(x^2) = 2x | ∫_0^b 2x dx = b^2",
            "formula_hi": "d/dx(x²) = 2x | ∫_0^b 2x dx = b²",
        },
        "svg_diagram": '<svg viewBox="0 0 320 90" width="100%" height="90"><line x1="30" y1="75" x2="290" y2="75" stroke="#64748b" stroke-width="1.5"/><line x1="50" y1="10" x2="50" y2="82" stroke="#64748b" stroke-width="1.5"/><path d="M 50 75 Q 140 70 230 15 L 230 75 Z" fill="#38bdf8" opacity="0.3"/><path d="M 50 75 Q 140 70 230 15" fill="none" stroke="#38bdf8" stroke-width="2.5"/><line x1="140" y1="72" x2="245" y2="18" stroke="#fbbf24" stroke-width="2"/><text x="150" y="65" fill="#34d399" font-size="11">∫ f(x)dx = Area</text></svg>',
    },
    "NCERT-G12-CS-ALGORITHMS": {
        "chapter_ref": "NCERT Class 12 Computer Science Ch. 5 & 6 • Searching, Sorting & Complexity",
        "learning_outcomes": [
            "NCF-SE CS-12.5: Implements and traces Linear Search and Binary Search, and compares O(n) vs O(log n) worst-case comparisons.",
            "LO-CS12.6: Compares Bubble Sort, Selection Sort, and Insertion Sort (O(n^2)) against divide-and-conquer Merge Sort (O(n log n)).",
        ],
        "inquiry_hook_en": "If a sorted school register has 1,024 student names, why does Binary Search need at most 11 checks while Linear Search could need all 1,024?",
        "inquiry_hook_hi": "यदि किसी क्रमबद्ध स्कूल रजिस्टर में 1,024 छात्रों के नाम हैं, तो बाइनरी सर्च को अधिकतम 11 जाँचों की आवश्यकता क्यों होती है जबकि लीनियर सर्च को 1,024 तक लग सकती हैं?",
        "concepts": [
            {
                "title_en": "1. Linear Search O(n) vs Binary Search O(log₂ n)",
                "title_hi": "1. लीनियर सर्च O(n) बनाम बाइनरी सर्च O(log₂ n)",
                "body_en": "Linear search checks elements one by one (works on unsorted data, worst case n comparisons). Binary search requires a sorted array and halves the search interval each step: mid = (low + high) // 2, taking at most floor(log₂ n) + 1 comparisons.",
                "body_hi": "लीनियर सर्च एक-एक करके जाँचता है (अधिकतम n तुलनाएँ)। बाइनरी सर्च क्रमबद्ध सूची में हर चरण में खोज क्षेत्र आधा करता है, जिससे केवल O(log₂ n) समय लगता है।",
            },
            {
                "title_en": "2. Sorting Algorithms & Asymptotic Time Complexity",
                "title_hi": "2. सॉर्टिंग एल्गोरिदम और समय जटिलता (Time Complexity)",
                "body_en": "Bubble Sort, Selection Sort, and Insertion Sort use nested loops, yielding O(n^2) worst-case time (~n(n-1)/2 comparisons). Merge Sort splits the array recursively and merges sorted halves in O(n log n) time.",
                "body_hi": "बबल, सिलेक्शन और इंसर्शन सॉर्ट में नेस्टेड लूप के कारण O(n²) समय लगता है, जबकि मर्ज सॉर्ट विभाजित-और-जीतो विधि से O(n log n) में काम करता है।",
            },
        ],
        "iks_note": "Acharya Pingala's Chandahshastra (c. 300 BCE) formalized binary representations (laghu/guru) and recursive halving/doubling algorithms (Prastara & Nashta).",
        "worked_examples": [
            {"q": "How many comparisons does Binary Search need in the worst case on a sorted list of 64 items?", "sol": "log₂(64) = 6, so at most 6 + 1 = 7 comparisons (half each step: 64 -> 32 -> 16 -> 8 -> 4 -> 2 -> 1)."},
            {"q": "How many total pairwise comparisons does Bubble Sort perform on 5 elements in the worst case?", "sol": "n(n - 1)/2 = 5 × 4 / 2 = 10 comparisons."},
        ],
        "glossary": [
            {"en": "Binary Search O(log n)", "hi": "बाइनरी सर्च O(log n)"},
            {"en": "Time Complexity (Big-O)", "hi": "समय जटिलता (बिग-ओ)"},
        ],
        "lle_vocab": {
            "algorithm": ["एल्गोरिदम (कलनविधि)", "एल्गोरिदम", "concept"],
            "complexity": ["जटिलता", "कॉम्प्लेक्सिटी", "concept"],
            "binary": ["द्विआधारी (बाइनरी)", "बाइनरी", "concept"],
            "sorted": ["क्रमबद्ध", "सॉर्टेड", "concept"],
            "iteration": ["पुनरावृत्ति", "इटरेशन", "concept"],
            "comparison": ["तुलना", "कम्पैरिज़न", "concept"],
            "logarithm": ["लघुगणक", "लॉगरिदम", "concept"],
            "recursion": ["पुनरावर्तन", "रिकर्शन", "concept"],
        },
        "sim_params": {
            "slider_label_en": "Input Size N (Elements)",
            "slider_label_hi": "इनपुट आकार N (तत्व)",
            "min": 8,
            "max": 1024,
            "default": 64,
            "step": 8,
            "unit": "items",
            "variables": {"linear_ops": "N", "binary_ops": "ceil(log2(N))", "quad_ops": "N^2"},
            "formula_en": "Binary O(log₂ N) << Linear O(N) << Bubble O(N^2)",
            "formula_hi": "बाइनरी O(log₂ N) << लीनियर O(N) << बबल O(N²)",
        },
        "svg_diagram": '<svg viewBox="0 0 320 90" width="100%" height="90"><rect x="20" y="18" width="280" height="22" rx="4" fill="#1e293b" stroke="#38bdf8"/><rect x="140" y="18" width="40" height="22" fill="#2ee6c5" opacity="0.8"/><text x="148" y="33" fill="#0f172a" font-size="11" font-weight="bold">mid</text><text x="35" y="64" fill="#fbbf24" font-size="11">N=1024: Linear=1024 ops | Binary≤11 ops</text><text x="85" y="80" fill="#34d399" font-size="11">O(log₂ n) Divide &amp; Conquer</text></svg>',
    },
    "NCERT-G08-GEO-RESOURCES": {
        "chapter_ref": "NCERT Class 8 Geography Ch. 1 • Resources & Sustainable Conservation",
        "learning_outcomes": [
            "NCF-SE G-8.1: Classifies natural, human-made, and human resources by origin, renewability, and distribution.",
            "LO-G8.2: Evaluates sustainable development principles (Reduce, Reuse, Recycle) to conserve water, soil, and energy.",
        ],
        "inquiry_hook_en": "Why is sunlight a renewable resource while coal takes millions of years to form, and how can a village conserve both water and soil without losing farm output?",
        "inquiry_hook_hi": "सूर्य का प्रकाश नवीकरणीय संसाधन क्यों है जबकि कोयले को बनने में लाखों वर्ष लगते हैं, और एक गाँव खेती की उपज घटाए बिना जल और मृदा का संरक्षण कैसे कर सकता है?",
        "concepts": [
            {
                "title_en": "1. Types of Resources: Natural, Human-Made & Human (संसाधनों के प्रकार)",
                "title_hi": "1. संसाधनों के प्रकार: प्राकृतिक, मानव-निर्मित और मानव संसाधन",
                "body_en": "Anything that has utility and value becomes a resource. Natural resources are classified as renewable (solar, wind, water) or non-renewable (coal, petroleum, natural gas). Human knowledge and skill transform raw materials into human-made resources.",
                "body_hi": "जिस वस्तु में उपयोगिता और मूल्य हो, वह संसाधन बन जाती है। प्राकृतिक संसाधन नवीकरणीय (सौर, पवन, जल) या अनवीकरणीय (कोयला, पेट्रोलियम) होते हैं। मानव ज्ञान और कौशल कच्चे माल को उपयोगी संसाधन बनाते हैं।",
            },
            {
                "title_en": "2. Resource Conservation & Sustainable Development (सतत पोषणीय विकास)",
                "title_hi": "2. संसाधन संरक्षण और सतत पोषणीय विकास",
                "body_en": "Using resources carefully and giving them time to renew is resource conservation. Sustainable development balances present needs with future generations through the 3Rs: Reduce, Reuse, and Recycle.",
                "body_hi": "संसाधनों का सतर्कतापूर्वक उपयोग करना और उन्हें नवीकरण के लिए समय देना संसाधन संरक्षण है। सतत पोषणीय विकास 3R (कम उपयोग, पुनः उपयोग, पुनर्चक्रण) द्वारा भविष्य की पीढ़ियों की आवश्यकताओं की रक्षा करता है।",
            },
        ],
        "iks_note": "Traditional Indian community-managed Johads (जोहड़), Baoris (बावड़ी), and sacred groves (Devrai / Oran) practiced localized water harvesting and biodiversity conservation for centuries.",
        "worked_examples": [
            {"q": "A village pond stores 2,000 kL of rainwater and drip irrigation saves 35% of water compared to flood irrigation. How much water is saved?", "sol": "Water saved = 35% of 2,000 kL = 0.35 × 2,000 = 700 kL."},
            {"q": "If a school replaces 40% of its 500 kWh monthly grid electricity with rooftop solar, how many kWh come from renewable solar energy?", "sol": "Solar energy = 40% of 500 kWh = 0.40 × 500 = 200 kWh."},
        ],
        "glossary": [
            {"en": "Renewable Resource", "hi": "नवीकरणीय संसाधन"},
            {"en": "Sustainable Development", "hi": "सतत पोषणीय विकास"},
        ],
        "lle_vocab": {
            "resource": ["संसाधन", "रिसोर्स", "concept"],
            "renewable": ["नवीकरणीय", "रिन्यूएबल", "concept"],
            "conservation": ["संरक्षण", "कंजर्वेशन", "concept"],
            "sustainable": ["सतत पोषणीय", "सस्टेनेबल", "concept"],
            "utility": ["उपयोगिता", "यूटिलिटी", "concept"],
            "stock": ["भंडार", "स्टॉक", "concept"],
            "recycle": ["पुनर्चक्रण", "रीसाइकल", "concept"],
            "watershed": ["जलसंभर", "वॉटरशेड", "concept"],
        },
        "sim_params": {
            "slider_label_en": "Conservation Efficiency (%)",
            "slider_label_hi": "संरक्षण दक्षता (%)",
            "min": 10,
            "max": 90,
            "default": 50,
            "step": 5,
            "unit": "%",
            "variables": {"base_demand_kl": 2000.0, "recharge_rate": 0.4},
            "formula_en": "Saved = Base_Demand × (Efficiency / 100)",
            "formula_hi": "बचत = कुल_माँग × (दक्षता / 100)",
        },
        "svg_diagram": '<svg viewBox="0 0 320 90" width="100%" height="90"><rect x="18" y="14" width="130" height="62" rx="8" fill="#1e293b" stroke="#34d399"/><text x="32" y="38" fill="#34d399" font-size="11" font-weight="bold">Renewable</text><text x="32" y="56" fill="#e2e8f0" font-size="10">Solar • Wind • Water</text><rect x="172" y="14" width="130" height="62" rx="8" fill="#1e293b" stroke="#fbbf24"/><text x="184" y="38" fill="#fbbf24" font-size="11" font-weight="bold">Non-Renewable</text><text x="184" y="56" fill="#e2e8f0" font-size="10">Coal • Oil • Minerals</text></svg>',
    },
    "NCERT-G09-ECON-PALAMPUR": {
        "chapter_ref": "NCERT Class 9 Economics Ch. 1 • The Story of Village Palampur & Factors of Production",
        "learning_outcomes": [
            "NCF-SE E-9.1: Identifies the four factors of production (Land, Labour, Physical Capital, Human Capital) in farm and non-farm enterprises.",
            "LO-E9.2: Analyzes multiple cropping, Green Revolution HYV inputs, and surplus distribution in rural economies.",
        ],
        "inquiry_hook_en": "In Village Palampur, land area is fixed—so how did farmers more than double their wheat harvest from 1,300 kg/hectare to 3,200 kg/hectare?",
        "inquiry_hook_hi": "पालमपुर गाँव में भूमि का क्षेत्रफल स्थिर है—फिर भी किसानों ने गेहूँ की उपज 1,300 किग्रा/हेक्टेयर से बढ़ाकर 3,200 किग्रा/हेक्टेयर से अधिक कैसे कर ली?",
        "concepts": [
            {
                "title_en": "1. Four Factors of Production (उत्पादन के चार कारक)",
                "title_hi": "1. उत्पादन के चार कारक: भूमि, श्रम, भौतिक पूँजी और मानव पूँजी",
                "body_en": "Every production activity combines four factors: (1) Land & natural resources, (2) Labour (human effort), (3) Physical Capital—split into Fixed Capital (tools, machines, buildings) and Working Capital (raw materials, cash in hand), and (4) Human Capital (knowledge and enterprise).",
                "body_hi": "प्रत्येक उत्पादन में चार कारक होते हैं: (1) भूमि, (2) श्रम, (3) भौतिक पूँजी—स्थायी पूँजी (औज़ार, मशीनें, भवन) और कार्यशील पूँजी (कच्चा माल, नकद मुद्रा), तथा (4) मानव पूँजी (ज्ञान और उद्यम)।",
            },
            {
                "title_en": "2. Multiple Cropping & Modern Farming in Palampur (बहुविध फसल प्रणाली)",
                "title_hi": "2. बहुविध फसल प्रणाली और आधुनिक कृषि",
                "body_en": "Growing more than one crop on a piece of land during a year (e.g., Jowar/Bajra in Kharif, Potato in Oct-Dec, Wheat in Rabi) is multiple cropping. Combined with electric tubewells and HYV seeds, it raises yield per hectare while non-farm activities (dairy, small manufacturing, transport) diversify village income.",
                "body_hi": "एक वर्ष में किसी भूमि पर एक से अधिक फसलें उगाना बहुविध फसल प्रणाली कहलाता है। सिंचाई और HYV बीजों के साथ-साथ डेयरी, लघु विनिर्माण और परिवहन जैसे गैर-कृषि कार्य ग्रामीण आय बढ़ाते हैं।",
            },
        ],
        "iks_note": "Traditional Indian Baranaja (बारहनाजा) mixed-cropping in Garhwal and cooperative village dairy/handloom guilds exemplify sustainable multi-crop resilience and shared rural capital.",
        "worked_examples": [
            {"q": "A Palampur farmer harvests 3,200 kg of wheat on 1 hectare, keeps 700 kg for family consumption, and sells the rest at Rs 22/kg. What is the marketable surplus revenue?", "sol": "Surplus = 3,200 - 700 = 2,500 kg. Revenue = 2,500 × 22 = Rs 55,000."},
            {"q": "If a farmer spends Rs 12,000 on seeds/fertilizers (working capital) and Rs 8,000 on hired labour, what is total working cost?", "sol": "Total working cost = 12,000 + 8,000 = Rs 20,000."},
        ],
        "glossary": [
            {"en": "Fixed vs Working Capital", "hi": "स्थायी बनाम कार्यशील पूँजी"},
            {"en": "Multiple Cropping", "hi": "बहुविध फसल प्रणाली"},
        ],
        "lle_vocab": {
            "production": ["उत्पादन", "प्रोडक्शन", "concept"],
            "capital": ["पूँजी", "कैपिटल", "concept"],
            "labour": ["श्रम", "लेबर", "concept"],
            "surplus": ["अधिशेष", "सरप्लस", "concept"],
            "irrigation": ["सिंचाई", "इरिगेशन", "concept"],
            "hectare": ["हेक्टेयर", "हेक्टेयर", "concept"],
            "cropping": ["फसल प्रणाली", "क्रॉपिंग", "concept"],
            "enterprise": ["उद्यम", "एंटरप्राइज", "concept"],
        },
        "sim_params": {
            "slider_label_en": "Cropping Intensity / Yield Factor (%)",
            "slider_label_hi": "फसल सघनता / उपज गुणक (%)",
            "min": 100,
            "max": 300,
            "default": 150,
            "step": 25,
            "unit": "%",
            "variables": {"base_yield_kg": 1300.0, "family_need_kg": 700.0},
            "formula_en": "Output = Base_Yield × (Intensity / 100) | Surplus = Output - Consumption",
            "formula_hi": "उपज = आधार_उपज × (सघनता / 100) | अधिशेष = उपज - उपभोग",
        },
        "svg_diagram": '<svg viewBox="0 0 320 90" width="100%" height="90"><rect x="14" y="18" width="66" height="54" rx="6" fill="#1e293b" stroke="#34d399"/><text x="30" y="49" fill="#34d399" font-size="11">Land</text><rect x="88" y="18" width="66" height="54" rx="6" fill="#1e293b" stroke="#38bdf8"/><text x="102" y="49" fill="#38bdf8" font-size="11">Labour</text><rect x="162" y="18" width="68" height="54" rx="6" fill="#1e293b" stroke="#fbbf24"/><text x="172" y="44" fill="#fbbf24" font-size="10">Physical</text><text x="176" y="57" fill="#fbbf24" font-size="10">Capital</text><rect x="238" y="18" width="68" height="54" rx="6" fill="#1e293b" stroke="#c084fc"/><text x="250" y="44" fill="#c084fc" font-size="10">Human</text><text x="250" y="57" fill="#c084fc" font-size="10">Capital</text></svg>',
    },
    "NCERT-G10-CHEM-ACIDS-BASES": {
        "chapter_ref": "NCERT Class 10 Science Ch. 2 • Acids, Bases, Salts & pH Scale",
        "learning_outcomes": [
            "NCF-SE C-10.2: Distinguishes acids and bases using indicators and H+(aq)/OH-(aq) ion behavior, and writes neutralisation equations.",
            "LO-C10.3: Applies the pH scale (0–14) to explain tooth decay, soil pH management, antacids, and preparation of industrial salts.",
        ],
        "inquiry_hook_en": "Why does rubbing baking soda (or soap) relieve a honeybee sting, whereas lemon juice turns turmeric paper yellow again after soap turned it reddish-brown?",
        "inquiry_hook_hi": "मधुमक्खी के डंक पर बेकिंग सोडा लगाने से आराम क्यों मिलता है, और साबुन से लाल-भूरा हुआ हल्दी का कागज़ नींबू के रस से फिर पीला क्यों हो जाता है?",
        "concepts": [
            {
                "title_en": "1. Acids, Bases, Indicators & Neutralisation (अम्ल, क्षारक और उदासीनीकरण)",
                "title_hi": "1. अम्ल, क्षारक, सूचक और उदासीनीकरण अभिक्रिया",
                "body_en": "Acids produce H+(aq) ions in water and turn blue litmus red; bases produce OH-(aq) ions and turn red litmus blue. When an acid reacts with a base, they neutralise each other to form salt and water: HCl(aq) + NaOH(aq) -> NaCl(aq) + H2O(l).",
                "body_hi": "अम्ल जल में H+(aq) आयन देते हैं और नीले लिटमस को लाल करते हैं; क्षारक OH-(aq) आयन देते हैं और लाल लिटमस को नीला करते हैं। अम्ल + क्षारक -> लवण + जल।",
            },
            {
                "title_en": "2. The pH Scale (0–14) & Everyday Salts (pH स्केल और लवण)",
                "title_hi": "2. pH स्केल (0–14) और दैनिक जीवन में लवण",
                "body_en": "pH = -log10[H+]. Pure water is neutral (pH 7). Values below 7 are acidic (gastric juice ~1.2, lemon ~2.2); values above 7 are basic (milk of magnesia ~10, NaOH ~14). Important salts from NaCl include Baking Soda (NaHCO3), Washing Soda (Na2CO3·10H2O), and Bleaching Powder (CaOCl2).",
                "body_hi": "pH = -log10[H+]। शुद्ध जल उदासीन (pH 7) होता है। 7 से कम मान अम्लीय और 7 से अधिक मान क्षारीय होते हैं। मुख्य लवण: बेकिंग सोडा (NaHCO3), धोने का सोडा (Na2CO3·10H2O)।",
            },
        ],
        "iks_note": "Indian Rasashastra and Ayurveda classified natural indicators like Haridra (turmeric) and Japa (hibiscus), and prepared alkaline Kshara (क्षार) from plant ash to balance acidity.",
        "worked_examples": [
            {"q": "A solution has hydrogen ion concentration [H+] = 10^-3 mol/L. Find its pH and state whether it is acidic or basic.", "sol": "pH = -log10(10^-3) = 3. Since pH < 7, the solution is acidic."},
            {"q": "If a soil sample has pH 4.5 (too acidic for crops), what should a farmer add to bring it near neutral pH 7?", "sol": "Add a mild base such as quicklime (CaO), slaked lime (Ca(OH)2), or chalk (CaCO3) to neutralise excess acid."},
        ],
        "glossary": [
            {"en": "pH Scale (0–14)", "hi": "pH स्केल (0–14)"},
            {"en": "Neutralisation", "hi": "उदासीनीकरण"},
        ],
        "lle_vocab": {
            "acid": ["अम्ल", "ऐसिड", "concept"],
            "base": ["क्षारक", "बेस", "concept"],
            "alkali": ["क्षार", "ऐल्कली", "concept"],
            "indicator": ["सूचक", "इंडिकेटर", "concept"],
            "neutralisation": ["उदासीनीकरण", "न्यूट्रलाइज़ेशन", "concept"],
            "salt": ["लवण", "सॉल्ट", "concept"],
            "hydrogen": ["हाइड्रोजन", "हाइड्रोजन", "concept"],
            "concentration": ["सांद्रता", "कॉन्सेंट्रेशन", "concept"],
        },
        "sim_params": {
            "slider_label_en": "Solution pH Value",
            "slider_label_hi": "विलयन का pH मान",
            "min": 0,
            "max": 14,
            "default": 7,
            "step": 1,
            "unit": "pH",
            "variables": {"neutral_ph": 7.0},
            "formula_en": "pH = -log10[H+] | pH + pOH = 14",
            "formula_hi": "pH = -log10[H+] | pH + pOH = 14",
        },
        "svg_diagram": '<svg viewBox="0 0 320 90" width="100%" height="90"><defs><linearGradient id="phGrad" x1="0" y1="0" x2="1" y2="0"><stop offset="0%" stop-color="#ef4444"/><stop offset="50%" stop-color="#22c55e"/><stop offset="100%" stop-color="#3b82f6"/></linearGradient></defs><rect x="20" y="25" width="280" height="22" rx="6" fill="url(#phGrad)"/><text x="22" y="65" fill="#f87171" font-size="11">0 (Acidic)</text><text x="135" y="65" fill="#4ade80" font-size="11">7 (Neutral)</text><text x="242" y="65" fill="#60a5fa" font-size="11">14 (Basic)</text></svg>',
    },
    "NCERT-G10-BIO-HEREDITY": {
        "chapter_ref": "NCERT Class 10 Science Ch. 8 • Heredity & Mendelian Genetics",
        "learning_outcomes": [
            "NCF-SE B-10.4: Explains how traits are inherited through dominant and recessive alleles across F1 and F2 generations.",
            "LO-B10.5: Computes monohybrid (3:1 / 1:2:1) and dihybrid (9:3:3:1) Punnett-square ratios and explains XX/XY sex determination.",
        ],
        "inquiry_hook_en": "When Mendel crossed a pure tall pea plant (TT) with a pure dwarf pea plant (tt), why were ALL F1 plants tall—yet dwarf plants reappeared in 1 out of 4 F2 plants?",
        "inquiry_hook_hi": "जब मेंडल ने शुद्ध लंबे मटर के पौधे (TT) और शुद्ध बौने पौधे (tt) का संकरण कराया, तो F1 पीढ़ी में सभी पौधे लंबे क्यों थे—लेकिन F2 पीढ़ी में 4 में से 1 पौधा फिर बौना कैसे हो गया?",
        "concepts": [
            {
                "title_en": "1. Mendel's Monohybrid Cross & Dominant/Recessive Traits (मेंडल का एकसंकर संकरण)",
                "title_hi": "1. मेंडल का एकसंकर संकरण: प्रभावी और अप्रभावी लक्षण",
                "body_en": "Each trait is controlled by two gene copies (alleles). Crossing TT × tt produces 100% heterozygous tall (Tt) in F1 because T is dominant over t. Selfing F1 (Tt × Tt) yields F2 genotypes 1 TT : 2 Tt : 1 tt and phenotypes 3 Tall : 1 Dwarf (75% Tall, 25% Dwarf).",
                "body_hi": "प्रत्येक लक्षण दो युग्मविकल्पी (alleles) से नियंत्रित होता है। TT × tt से F1 में सभी Tt (लंबे) बनते हैं। Tt × Tt से F2 में जीनप्ररूप 1:2:1 और लक्षणप्ररूप 3 लंबे : 1 बौना (75% : 25%) प्राप्त होता है।",
            },
            {
                "title_en": "2. Dihybrid Cross (9:3:3:1) & Human Sex Determination (लिंग निर्धारण)",
                "title_hi": "2. द्विसंकर संकरण (9:3:3:1) और मानव में लिंग निर्धारण",
                "body_en": "Independent assortment of two traits (e.g., Round Yellow RRYY × Wrinkled Green rryy) gives a 9:3:3:1 phenotypic ratio in F2. In humans, mothers are XX and fathers are XY; inheriting X from father gives XX (girl, 50%), while Y gives XY (boy, 50%).",
                "body_hi": "दो लक्षणों के स्वतंत्र अपव्यूहन से F2 में 9:3:3:1 अनुपात मिलता है। मानव में माता XX और पिता XY होते हैं; पिता से X मिलने पर XX (50%) और Y मिलने पर XY (50%) संतान होती है।",
            },
        ],
        "iks_note": "Ancient Indian medical text Charaka Samhita described Beeja (germplasm), Beejabhaga (chromosome-like part), and Beejabhagavayava (gene-like unit) governing inherited traits.",
        "worked_examples": [
            {"q": "In a monohybrid cross between two heterozygous tall pea plants (Tt × Tt), 160 F2 offspring are grown. How many are expected to be tall?", "sol": "Phenotypic ratio is 3 Tall : 1 Dwarf (3/4 = 75% tall). Expected tall plants = (3/4) × 160 = 120."},
            {"q": "In a dihybrid F2 cross of 16 equally likely combinations, how many combinations show both recessive traits (rryy)?", "sol": "From the 9:3:3:1 ratio, only 1 out of 16 combinations is double recessive (rryy)."},
        ],
        "glossary": [
            {"en": "Dominant / Recessive Allele", "hi": "प्रभावी / अप्रभावी युग्मविकल्पी"},
            {"en": "Genotype vs Phenotype", "hi": "जीनप्ररूप बनाम लक्षणप्ररूप"},
        ],
        "lle_vocab": {
            "heredity": ["आनुवंशिकता", "हेरेडिटी", "concept"],
            "trait": ["लक्षण", "ट्रेट", "concept"],
            "dominant": ["प्रभावी", "डोमिनेंट", "concept"],
            "recessive": ["अप्रभावी", "रिसेसिव", "concept"],
            "allele": ["युग्मविकल्पी", "अलील", "concept"],
            "genotype": ["जीनप्ररूप", "जीनोटाइप", "concept"],
            "phenotype": ["लक्षणप्ररूप", "फीनोटाइप", "concept"],
            "chromosome": ["गुणसूत्र", "क्रोमोसोम", "concept"],
        },
        "sim_params": {
            "slider_label_en": "F2 Offspring Sample Size (N)",
            "slider_label_hi": "F2 संतति की कुल संख्या (N)",
            "min": 40,
            "max": 400,
            "default": 160,
            "step": 20,
            "unit": "plants",
            "variables": {"tall_ratio": 0.75, "dwarf_ratio": 0.25},
            "formula_en": "Expected Tall = 0.75 × N | Expected Dwarf = 0.25 × N",
            "formula_hi": "अपेक्षित लंबे = 0.75 × N | अपेक्षित बौने = 0.25 × N",
        },
        "svg_diagram": '<svg viewBox="0 0 320 90" width="100%" height="90"><rect x="70" y="10" width="85" height="32" fill="#1e293b" stroke="#34d399"/><text x="103" y="30" fill="#34d399" font-size="12">TT</text><rect x="155" y="10" width="85" height="32" fill="#1e293b" stroke="#34d399"/><text x="188" y="30" fill="#34d399" font-size="12">Tt</text><rect x="70" y="42" width="85" height="32" fill="#1e293b" stroke="#34d399"/><text x="103" y="62" fill="#34d399" font-size="12">Tt</text><rect x="155" y="42" width="85" height="32" fill="#1e293b" stroke="#fbbf24"/><text x="190" y="62" fill="#fbbf24" font-size="12">tt</text><text x="95" y="86" fill="#38bdf8" font-size="10">F2 Ratio: 3 Tall : 1 Dwarf</text></svg>',
    },
    "NCERT-G01-HIN-VARNAMALA": {
        "chapter_ref": "NCERT Class 1 Hindi (Sarangi) Ch. 1-3 • Swar & Vyanjan Phonics (वर्णमाला)",
        "learning_outcomes": [
            "NIPUN Bharat FLN-H1.1: Recognizes and sounds out Hindi Swar (अ-अः) and Vyanjan (क-ज्ञ) with matra awareness.",
            "LO-H1.2: Blends consonant-vowel aksharas to read and form familiar 2- and 3-akshara everyday words.",
        ],
        "inquiry_hook_en": "How do 13 Swar (vowels) and 33 Vyanjan (consonants) combine like musical notes to form every word in Sarangi?",
        "inquiry_hook_hi": "सारंगी की हर कहानी और कविता के शब्द सिर्फ़ 13 स्वर और 33 व्यंजन के मिलने से कैसे बन जाते हैं?",
        "concepts": [
            {
                "title_en": "1. Swar (Vowels) & Matra Signs (स्वर और मात्राएँ)",
                "title_hi": "1. स्वर (अ से अः) और मात्राओं की पहचान",
                "body_en": "Hindi Varnamala has 13 Swar (अ, आ, इ, ई, उ, ऊ, ऋ, ए, ऐ, ओ, औ, अं, अः). When a vowel joins a consonant, it takes a compact Matra form—for example, क + आ = का (ka) and क + इ = कि (ki).",
                "body_hi": "हिंदी वर्णमाला में 13 स्वर (अ से अः) होते हैं। जब कोई स्वर व्यंजन से जुड़ता है, तो वह मात्रा का रूप लेता है—जैसे क + आ = का और क + इ = कि।",
            },
            {
                "title_en": "2. Vyanjan Varga & Akshara Blending (व्यंजन वर्ग और शब्द निर्माण)",
                "title_hi": "2. व्यंजन (क से ह) और अक्षर जोड़कर शब्द बनाना",
                "body_en": "The 33 core Vyanjan are grouped into 5 Vargas (क, च, ट, त, प) plus Antastha (य, र, ल, व) and Ushma (श, ष, स, ह). Blending aksharas in sequence builds words like क + म + ल = कमल (lotus) and न + ल = नल (tap).",
                "body_hi": "33 मूल व्यंजन पाँच वर्गों (क, च, ट, त, प) तथा य-र-ल-व और श-ष-स-ह में बँटे हैं। अक्षरों को क्रम से जोड़ने पर क + म + ल = कमल और न + ल = नल जैसे शब्द बनते हैं।",
            },
        ],
        "iks_note": "Panini's Ashtadhyayi and traditional Varnamala arranged Devanagari letters scientifically by vocal-tract articulation: Guttural (कंठ्य क-वर्ग), Palatal (तालव्य च-वर्ग), Retroflex (मूर्धन्य ट-वर्ग), Dental (दंत्य त-वर्ग), and Labial (ओष्ठ्य प-वर्ग).",
        "worked_examples": [
            {"q": "Count the total core Varnamala letters when combining 13 Swar and 33 Vyanjan.", "sol": "13 Swar + 33 Vyanjan = 46 core Varnamala aksharas."},
            {"q": "How many aksharas are blended to form the word 'कमल' (क + म + ल)?", "sol": "There are 3 aksharas: क (ka), म (ma), and ल (la)."},
        ],
        "glossary": [
            {"en": "Swar (Vowels)", "hi": "स्वर (अ–अः)"},
            {"en": "Vyanjan (Consonants)", "hi": "व्यंजन (क–ह)"},
            {"en": "Matra (Vowel Sign)", "hi": "मात्रा (ा, ि, ी, ु, ू)"},
        ],
        "lle_vocab": {
            "vowel": ["स्वर", "स्व-र (अ, आ, इ)", "concept"],
            "consonant": ["व्यंजन", "व्यं-ज-न (क, ख, ग)", "concept"],
            "syllable": ["अक्षर", "अ-क्ष-र", "concept"],
            "vowel sign": ["मात्रा", "मा-त्रा (ा, ि, ी)", "concept"],
            "alphabet": ["वर्णमाला", "व-र्ण-मा-ला", "concept"],
            "lotus": ["कमल", "क-म-ल", "concept"],
            "mango": ["आम", "आ-म", "concept"],
            "sound": ["ध्वनि", "ध्व-नि", "concept"],
        },
        "sim_params": {
            "slider_label_en": "Varnamala Akshara Index (1-46)",
            "slider_label_hi": "वर्णमाला अक्षर क्रमांक (1-46)",
            "min": 1,
            "max": 46,
            "default": 14,
            "step": 1,
            "unit": "akshara",
            "variables": {"swar_count": 13, "vyanjan_count": 33},
            "formula_en": "Total Core Letters = 13 Swar + 33 Vyanjan = 46 Aksharas",
            "formula_hi": "कुल मूल वर्ण = 13 स्वर + 33 व्यंजन = 46 अक्षर",
        },
        "svg_diagram": '<svg viewBox="0 0 320 90" width="100%" height="90"><rect x="14" y="16" width="88" height="58" rx="8" fill="#1e293b" stroke="#fbbf24"/><text x="26" y="42" fill="#fbbf24" font-size="12">Swar (13)</text><text x="26" y="59" fill="#fde68a" font-size="11">अ आ इ ई</text><rect x="114" y="16" width="96" height="58" rx="8" fill="#1e293b" stroke="#38bdf8"/><text x="124" y="42" fill="#38bdf8" font-size="12">Vyanjan (33)</text><text x="128" y="59" fill="#bae6fd" font-size="11">क ख ग घ</text><rect x="222" y="16" width="84" height="58" rx="8" fill="#1e293b" stroke="#34d399"/><text x="234" y="42" fill="#34d399" font-size="12">Akshara</text><text x="236" y="59" fill="#a7f3d0" font-size="12">कमल = 3</text></svg>',
    },
    "NCERT-G03-EVS-WATER": {
        "chapter_ref": "NCERT Class 3 EVS (Looking Around) Ch. 3 • Water O' Water & Conservation",
        "learning_outcomes": [
            "NCF-SE EVS-3.2: Identifies natural water sources (rain, rivers, wells, ponds) and daily household water uses.",
            "LO-EVS3.3: Estimates daily family water consumption in litres and practices rainwater harvesting and leak prevention.",
        ],
        "inquiry_hook_en": "If a single dripping tap wastes 15 litres of clean water every day, how many litres of water can we save in a week just by fixing it?",
        "inquiry_hook_hi": "अगर एक टपकता नल रोज़ 15 लीटर साफ़ पानी बर्बाद करता है, तो उसे ठीक करके हम एक सप्ताह में कितने लीटर पानी बचा सकते हैं?",
        "concepts": [
            {
                "title_en": "1. Sources & Three Forms of Water (जल के स्रोत और तीन रूप)",
                "title_hi": "1. जल के स्रोत और तीन रूप (ठोस, द्रव, गैस)",
                "body_en": "Rain is the primary natural source of freshwater that fills rivers, ponds, lakes, and underground wells. Water exists in three forms in nature: solid (ice/snow), liquid (drinking water), and gas (water vapour/steam).",
                "body_hi": "वर्षा मीठे पानी का मुख्य प्राकृतिक स्रोत है जिससे नदियाँ, तालाब, झीलें और कुएँ भरते हैं। प्रकृति में जल तीन रूपों में मिलता है: ठोस (बर्फ़), द्रव (पानी) और गैस (भाप/जलवाष्प)।",
            },
            {
                "title_en": "2. Water Conservation & Reuse at Home (जल संरक्षण और पुनः उपयोग)",
                "title_hi": "2. जल संरक्षण, वर्षा जल संचयन और पुनः उपयोग",
                "body_en": "We can save water daily by turning off taps while brushing, fixing dripping taps immediately, using a bucket instead of a hose, and reusing vegetable-washing water for garden plants.",
                "body_hi": "ब्रश करते समय नल बंद रखकर, टपकते नल तुरंत ठीक करवाकर, पाइप की जगह बाल्टी से नहाकर और सब्ज़ी धोने के पानी को पौधों में डालकर हम रोज़ पानी बचा सकते हैं।",
            },
        ],
        "iks_note": "Traditional Indian water harvesting systems—Rajasthan's Tankas and Johads, Gujarat's Vav (stepwells), and community ponds (Talabs)—stored monsoon rainwater sustainably for dry summer months.",
        "worked_examples": [
            {"q": "A repaired tap stops a leak of 15 litres per day. How much water is saved in 7 days?", "sol": "Weekly water saved = 15 litres/day × 7 days = 105 litres."},
            {"q": "A family of 4 uses 20 litres of water per person for drinking and cooking each day. What is the total daily water needed?", "sol": "Total daily water = 4 × 20 = 80 litres."},
        ],
        "glossary": [
            {"en": "Water Conservation", "hi": "जल संरक्षण"},
            {"en": "Rainwater Harvesting", "hi": "वर्षा जल संचयन"},
        ],
        "lle_vocab": {
            "water": ["जल", "ज-ल / पा-नी", "concept"],
            "rain": ["वर्षा", "व-र्षा / बा-रि-श", "concept"],
            "river": ["नदी", "न-दी", "concept"],
            "well": ["कुआँ", "कु-आँ", "concept"],
            "pond": ["तालाब", "ता-ला-ब", "concept"],
            "bucket": ["बाल्टी", "बा-ल्टी", "concept"],
            "conservation": ["संरक्षण", "सं-र-क्ष-ण", "concept"],
            "droplet": ["बूँद", "बूँ-द", "concept"],
        },
        "sim_params": {
            "slider_label_en": "Daily Water Saved per Household (Litres/day)",
            "slider_label_hi": "प्रतिदिन बचाया गया पानी (लीटर/दिन)",
            "min": 5,
            "max": 100,
            "default": 15,
            "step": 5,
            "unit": "L/day",
            "variables": {"days_per_week": 7, "bucket_litres": 15.0},
            "formula_en": "Weekly Water Saved (L) = Daily_Saved × 7 | Buckets = Weekly_Saved / 15",
            "formula_hi": "साप्ताहिक बचत (लीटर) = दैनिक_बचत × 7 | बाल्टियाँ = साप्ताहिक_बचत / 15",
        },
        "svg_diagram": '<svg viewBox="0 0 320 90" width="100%" height="90"><rect x="16" y="16" width="84" height="58" rx="8" fill="#1e293b" stroke="#38bdf8"/><text x="34" y="42" fill="#38bdf8" font-size="12">Rain</text><text x="28" y="58" fill="#bae6fd" font-size="10">Source</text><line x1="100" y1="45" x2="124" y2="45" stroke="#38bdf8" stroke-width="2"/><rect x="124" y="16" width="86" height="58" rx="8" fill="#1e293b" stroke="#34d399"/><text x="136" y="42" fill="#34d399" font-size="12">Harvest</text><text x="134" y="58" fill="#a7f3d0" font-size="10">Tank / Well</text><line x1="210" y1="45" x2="232" y2="45" stroke="#34d399" stroke-width="2"/><rect x="232" y="16" width="74" height="58" rx="8" fill="#1e293b" stroke="#fbbf24"/><text x="242" y="42" fill="#fbbf24" font-size="12">Reuse</text><text x="242" y="58" fill="#fde68a" font-size="10">Save 105L</text></svg>',
    },
    "NCERT-G04-MATH-MULTIPLICATION": {
        "chapter_ref": "NCERT Class 4 Maths (Math-Magic) • Multiplication & Equal Groups",
        "learning_outcomes": [
            "NCF-SE M-4.2: Models multiplication as repeated addition, equal groups, and rectangular arrays.",
            "LO-M4.3: Applies place-value splitting (distributive property) to multiply 2-digit numbers mentally.",
        ],
        "inquiry_hook_en": "A school garden has 6 rows of marigold saplings with 14 saplings in each row. How can you find all 84 saplings in two quick mental steps?",
        "inquiry_hook_hi": "स्कूल के बगीचे में गेंदे के पौधों की 6 कतारें हैं और हर कतार में 14 पौधे हैं। दो आसान चरणों में कुल 84 पौधे कैसे गिन सकते हैं?",
        "concepts": [
            {
                "title_en": "1. Equal Groups & Rectangular Arrays (समान समूह और सारणी)",
                "title_hi": "1. समान समूह, बार-बार जोड़ और गुणन सारणी",
                "body_en": "Multiplication is fast repeated addition of equal groups. Having 5 baskets with 8 guavas in each means 8 + 8 + 8 + 8 + 8 = 5 × 8 = 40 guavas.",
                "body_hi": "समान समूहों को बार-बार जोड़ने का तेज़ तरीका गुणा है। यदि 5 टोकरियों में प्रत्येक में 8 अमरूद हैं, तो कुल = 8 + 8 + 8 + 8 + 8 = 5 × 8 = 40 अमरूद।",
            },
            {
                "title_en": "2. Splitting by Tens & Ones (दहाई और इकाई में बाँटकर गुणा)",
                "title_hi": "2. दहाई और इकाई में तोड़कर मानसिक गुणा",
                "body_en": "To multiply 6 × 14 mentally, split 14 into 10 + 4. Multiply each part by 6: (6 × 10) + (6 × 4) = 60 + 24 = 84.",
                "body_hi": "6 × 14 को मन में गुणा करने के लिए 14 को 10 + 4 में तोड़ें। फिर दोनों भागों को 6 से गुणा करें: (6 × 10) + (6 × 4) = 60 + 24 = 84।",
            },
        ],
        "iks_note": "Traditional Indian mental math (Ganita) used place-value splitting (Khanda-gunana) and lattice grids (Gomutrika) to multiply multi-digit numbers accurately without paper.",
        "worked_examples": [
            {"q": "Find the total saplings in 6 rows with 14 saplings in each row.", "sol": "6 × 14 = (6 × 10) + (6 × 4) = 60 + 24 = 84 saplings."},
            {"q": "A classroom has 8 boxes with 12 pencils in each box. How many pencils are there in total?", "sol": "8 × 12 = (8 × 10) + (8 × 2) = 80 + 16 = 96 pencils."},
        ],
        "glossary": [
            {"en": "Equal Groups", "hi": "समान समूह"},
            {"en": "Product", "hi": "गुणनफल"},
        ],
        "lle_vocab": {
            "multiplication": ["गुणा", "गु-णा", "concept"],
            "equal": ["समान", "स-मा-न", "concept"],
            "group": ["समूह", "स-मू-ह", "concept"],
            "row": ["पंक्ति", "पं-क्ति / क-ता-र", "concept"],
            "product": ["गुणनफल", "गु-ण-न-फ-ल", "concept"],
            "array": ["सारणी", "सा-र-णी", "concept"],
            "double": ["दोगुना", "दो-गु-ना", "concept"],
            "total": ["कुल", "कु-ल", "concept"],
        },
        "sim_params": {
            "slider_label_en": "Number of Equal Groups (Rows)",
            "slider_label_hi": "समान समूहों (कतारों) की संख्या",
            "min": 1,
            "max": 12,
            "default": 6,
            "step": 1,
            "unit": "groups",
            "variables": {"items_per_group": 14},
            "formula_en": "Total = Groups × Items_per_Group",
            "formula_hi": "कुल = समूह × प्रति_समूह_वस्तुएँ",
        },
        "svg_diagram": '<svg viewBox="0 0 320 90" width="100%" height="90"><rect x="20" y="14" width="130" height="62" rx="8" fill="#1e293b" stroke="#38bdf8"/><circle cx="44" cy="30" r="5" fill="#fbbf24"/><circle cx="72" cy="30" r="5" fill="#fbbf24"/><circle cx="100" cy="30" r="5" fill="#fbbf24"/><circle cx="128" cy="30" r="5" fill="#fbbf24"/><circle cx="44" cy="46" r="5" fill="#fbbf24"/><circle cx="72" cy="46" r="5" fill="#fbbf24"/><circle cx="100" cy="46" r="5" fill="#fbbf24"/><circle cx="128" cy="46" r="5" fill="#fbbf24"/><circle cx="44" cy="62" r="5" fill="#fbbf24"/><circle cx="72" cy="62" r="5" fill="#fbbf24"/><circle cx="100" cy="62" r="5" fill="#fbbf24"/><circle cx="128" cy="62" r="5" fill="#fbbf24"/><text x="172" y="42" fill="#34d399" font-size="13">3 Rows × 4 = 12</text><text x="172" y="60" fill="#bae6fd" font-size="11">Equal Groups</text></svg>',
    },
    "NCERT-G05-EVS-PLANTS": {
        "chapter_ref": "NCERT Class 5 EVS (Looking Around) Ch. 5 • Seeds, Germination & Dispersal",
        "learning_outcomes": [
            "NCF-SE EVS-5.1: Identifies seed parts (seed coat, cotyledon, embryo) and conditions needed for germination (water, air, warmth).",
            "LO-EVS5.2: Classifies seed dispersal mechanisms—wind, water, animals, and bursting pods—and explains their ecological role.",
        ],
        "inquiry_hook_en": "Why do soaked chana (chickpea) seeds sprout in a damp cotton cloth within two days, while dry chana seeds inside a sealed jar stay unchanged for months?",
        "inquiry_hook_hi": "गीले कपड़े में बंधे चने के बीज दो दिन में अंकुरित क्यों हो जाते हैं, जबकि सूखे डिब्बे में रखे चने महीनों तक वैसे ही क्यों रहते हैं?",
        "concepts": [
            {
                "title_en": "1. Seed Structure & Germination (बीज की संरचना और अंकुरण)",
                "title_hi": "1. बीज के भाग और अंकुरण की शर्तें (पानी, हवा, गर्माहट)",
                "body_en": "A seed has a protective seed coat, food-storing cotyledons, and a baby plant (embryo). Germination requires three essentials: water (to soften the coat), air (oxygen for energy), and warmth. The radicle grows down as the root and the plumule grows up as the shoot.",
                "body_hi": "बीज में बाहरी आवरण (बीजावरण), भोजन संचित करने वाले बीजपत्र और नन्हा पौधा (भ्रूण) होता है। अंकुरण के लिए तीन चीज़ें ज़रूरी हैं: पानी, हवा (ऑक्सीजन) और उचित गर्माहट।",
            },
            {
                "title_en": "2. Agents of Seed Dispersal (बीज प्रकीर्णन के माध्यम)",
                "title_hi": "2. बीज प्रकीर्णन: हवा, पानी, जीव-जंतु और फल का फटना",
                "body_en": "Plants scatter seeds so seedlings do not crowd each other for sunlight and water. Dispersal happens via Wind (light winged/hairy seeds like dandelion, drumstick), Water (floating coconut), Animals/Birds (hooks or juicy fruits), and Bursting pods (pea, balsam).",
                "body_hi": "पौधे धूप और पानी की होड़ से बचने के लिए बीजों को दूर फैलाते हैं। इसके चार मुख्य माध्यम हैं: हवा (हल्के/रोएँदार बीज), पानी (नारियल), पशु-पक्षी (काँटेदार या रसीले फल) और फली का फटना (मटर)।",
            },
        ],
        "iks_note": "India's Beej Bachao Andolan and community seed banks preserve hardy indigenous millet, pulse, and paddy seeds in earthen pots coated with dried neem leaves and ash.",
        "worked_examples": [
            {"q": "A student soaks 20 moong seeds in damp cotton and 17 sprout. What is the germination percentage?", "sol": "Germination % = (17 / 20) × 100 = 85%."},
            {"q": "If 1 pea pod bursts and scatters 8 seeds, how many seeds are dispersed by 5 bursting pods?", "sol": "Total dispersed seeds = 5 × 8 = 40 seeds."},
        ],
        "glossary": [
            {"en": "Germination", "hi": "अंकुरण"},
            {"en": "Seed Dispersal", "hi": "बीज प्रकीर्णन"},
        ],
        "lle_vocab": {
            "seed": ["बीज", "बी-ज", "concept"],
            "germination": ["अंकुरण", "अं-कु-र-ण", "concept"],
            "sprout": ["अंकुर", "अं-कु-र", "concept"],
            "root": ["जड़", "ज-ड़", "concept"],
            "stem": ["तना", "त-ना", "concept"],
            "leaf": ["पत्ती", "प-त्ती", "concept"],
            "dispersal": ["प्रकीर्णन", "प्र-की-र्ण-न", "concept"],
            "soil": ["मिट्टी", "मि-ट्टी", "concept"],
        },
        "sim_params": {
            "slider_label_en": "Moisture & Warmth Level (%)",
            "slider_label_hi": "नमी और गर्माहट का स्तर (%)",
            "min": 0,
            "max": 100,
            "default": 70,
            "step": 10,
            "unit": "%",
            "variables": {"total_seeds": 20},
            "formula_en": "Sprouted Seeds = Total_Seeds × (Moisture_Factor / 100)",
            "formula_hi": "अंकुरित बीज = कुल_बीज × (नमी_गुणक / 100)",
        },
        "svg_diagram": '<svg viewBox="0 0 320 90" width="100%" height="90"><ellipse cx="52" cy="52" rx="18" ry="12" fill="#92400e" stroke="#fbbf24"/><text x="36" y="78" fill="#fde68a" font-size="10">Seed</text><line x1="78" y1="50" x2="112" y2="50" stroke="#38bdf8" stroke-width="2"/><ellipse cx="145" cy="52" rx="16" ry="10" fill="#92400e" stroke="#34d399"/><path d="M145 42 Q150 22 162 18" stroke="#4ade80" stroke-width="3" fill="none"/><path d="M145 62 Q142 74 136 80" stroke="#fbbf24" stroke-width="2" fill="none"/><text x="122" y="88" fill="#a7f3d0" font-size="10">Sprout</text><line x1="176" y1="50" x2="210" y2="50" stroke="#34d399" stroke-width="2"/><text x="218" y="42" fill="#38bdf8" font-size="11">Wind / Water</text><text x="218" y="58" fill="#34d399" font-size="11">Animals / Burst</text></svg>',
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
