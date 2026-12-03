"""
K-12 NEP 2020 Curriculum Matrix & Competency Scaffolding (Nursery–Class 12)
Defines stage-appropriate pedagogy, simulation tiers, bilingual Hindi/English Q&A
with 4-tier progressive hints (H1 -> H4) and zero-spoiler misconception feedback (m),
low-literacy audio hooks, and finger-scratchpad settings across all 4 NEP stages:
  - FOUNDATIONAL_K_2 (Nursery–Class 2)
  - PREPARATORY_3_5 (Class 3–5)
  - MIDDLE_6_8 (Class 6–8)
  - SECONDARY_9_12 (Class 9–12)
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
    "NCERT-G01-MATH-COUNTING": [
        {
            "id": "G01-Q1",
            "en": "1 bundle of 10 sticks + 4 loose sticks equals which number?",
            "hi": "10 तीलियों का 1 बंडल + 4 खुली तीलियाँ किस संख्या के बराबर हैं?",
            "options_en": ["14", "41", "104"],
            "options_hi": ["14", "41", "104"],
            "correct_index": 0,
            "hints_en": [
                "Think about place value: Tens come first, Ones come second.",
                "Look at the Counting Lab: 1 Ten-bundle sits on the left, 4 single dots on the right.",
                "41 would mean 4 bundles of ten, which is much larger than one bundle.",
                "Combine 1 Ten (10) + 4 Ones (4) to get the two-digit number.",
            ],
            "hints_hi": [
                "स्थानीय मान सोचें: दहाई पहले और इकाई बाद में आती है।",
                "गिनती लैब देखें: बाएँ 1 दहाई का बंडल और दाएँ 4 खुली तीलियाँ हैं।",
                "41 का अर्थ 4 दहाई के बंडल होगा, जो बहुत अधिक है।",
                "1 दहाई (10) और 4 इकाई (4) को जोड़कर दो अंकों की संख्या लिखें।",
            ],
            "m_en": [
                "",
                "You swapped the Tens and Ones digits—check which digit represents bundles of 10.",
                "Writing 10 and 4 side-by-side creates a 3-digit number; add 10 + 4 instead.",
            ],
            "m_hi": [
                "",
                "आपने दहाई और इकाई के अंक बदल दिए हैं—जाँचें कि 10 का बंडल कौन-सा अंक है।",
                "10 और 4 को साथ लिखने से तीन अंकों की संख्या बनती है; दोनों को जोड़ें।",
            ],
        },
        {
            "id": "G01-Q2",
            "en": "In skip counting by 5s (5, 10, 15, ...), what comes next?",
            "hi": "5-5 की छलाँग गिनती (5, 10, 15, ...) में अगली संख्या क्या होगी?",
            "options_en": ["16", "20", "25"],
            "options_hi": ["16", "20", "25"],
            "correct_index": 1,
            "hints_en": [
                "Each jump adds the same step size.",
                "Count 5 fingers forward starting after 15.",
                "16 only adds 1, and 25 jumps by 10.",
                "Compute 15 + 5 on the scratchpad.",
            ],
            "hints_hi": [
                "हर छलाँग में समान संख्या जुड़ती है।",
                "15 के बाद 5 उँगलियाँ आगे गिनें।",
                "16 केवल 1 आगे है, और 25 में 10 की छलाँग है।",
                "स्क्रैचपैड पर 15 + 5 की गणना करें।",
            ],
            "m_en": [
                "That adds only 1 instead of a full jump of 5.",
                "",
                "That skips two steps ahead instead of one.",
            ],
            "m_hi": [
                "यह केवल 1 जोड़ता है, 5 की पूरी छलाँग नहीं।",
                "",
                "यह एक के बजाय दो छलाँग आगे चला गया।",
            ],
        },
    ],
    "NCERT-G04-SCI-FORCE-MOTION": [
        {
            "id": "G04-Q1",
            "en": "Why does a rolling ball slow down and stop on a rough mud path?",
            "hi": "खुरदरी कच्ची सड़क पर लुढ़कती गेंद धीरे होकर क्यों रुक जाती है?",
            "options_en": ["Friction opposes motion", "Gravity pushes it sideways", "Air vanishes"],
            "options_hi": ["घर्षण गति का विरोध करता है", "गुरुत्वाकर्षण बगल में धक्का देता है", "हवा गायब हो जाती है"],
            "correct_index": 0,
            "hints_en": [
                "Think about the contact force between the ball and the ground.",
                "Look at the red arrow pointing opposite to motion in the Force & Motion Lab.",
                "Gravity pulls downward, not sideways; air does not disappear.",
                "Identify the surface contact force that always opposes sliding or rolling.",
            ],
            "hints_hi": [
                "गेंद और जमीन के बीच संपर्क बल के बारे में सोचें।",
                "बल और गति लैब में गति की विपरीत दिशा वाले लाल तीर को देखें।",
                "गुरुत्वाकर्षण नीचे की ओर खींचता है, बगल में नहीं।",
                "उस संपर्क बल को पहचानें जो हमेशा गति का विरोध करता है।",
            ],
            "m_en": [
                "",
                "Gravity acts vertically downward toward Earth's center, not horizontally against rolling.",
                "Air remains around the ball; a surface contact force slows it down.",
            ],
            "m_hi": [
                "",
                "गुरुत्वाकर्षण नीचे की ओर लगता है, क्षैतिज दिशा में नहीं।",
                "हवा मौजूद रहती है; सतह का संपर्क बल गति को धीमा करता है।",
            ],
        },
        {
            "id": "G04-Q2",
            "en": "Two students push a cart in the same direction with 15 N and 25 N. What is the net force?",
            "hi": "दो विद्यार्थी एक गाड़ी को एक ही दिशा में 15 N और 25 N से धक्का देते हैं। कुल बल कितना है?",
            "options_en": ["10 N", "40 N", "25 N"],
            "options_hi": ["10 N", "40 N", "25 N"],
            "correct_index": 1,
            "hints_en": [
                "Forces in the same direction combine together.",
                "Slide the force parameter in the lab to watch the combined push arrow grow.",
                "Subtracting (25 - 15) applies only when forces push in opposite directions.",
                "Add the magnitudes: 15 N + 25 N.",
            ],
            "hints_hi": [
                "एक ही दिशा में लगने वाले बल आपस में जुड़ते हैं।",
                "लैब में बल स्लाइडर चलाकर संयुक्त धक्के का तीर देखें।",
                "घटाव (25 - 15) केवल विपरीत दिशा के बलों में होता है।",
                "दोनों बलों को जोड़ें: 15 N + 25 N।",
            ],
            "m_en": [
                "Subtraction applies only when two forces act in opposite directions.",
                "",
                "Both students are pushing together, so the smaller force also contributes.",
            ],
            "m_hi": [
                "घटाव केवल तब होता है जब बल विपरीत दिशाओं में लगें।",
                "",
                "दोनों एक साथ धक्का दे रहे हैं, इसलिए पहला बल भी जुड़ेगा।",
            ],
        },
    ],
    "NCERT-G06-MATH-FRACTIONS": [
        {
            "id": "G06-Q1",
            "en": "Which fraction is strictly equivalent to 2/3?",
            "hi": "निम्नलिखित में से कौन-सी भिन्न 2/3 के तुल्य (equivalent) है?",
            "options_en": ["4/9", "6/9", "3/2"],
            "options_hi": ["4/9", "6/9", "3/2"],
            "correct_index": 1,
            "hints_en": [
                "An equivalent fraction scales both numerator and denominator by the same factor.",
                "Watch the Fraction Bar Lab: shaded length stays identical when both parts scale together.",
                "3/2 is the reciprocal (> 1), and 4/9 multiplies top by 2 but bottom by 3.",
                "Multiply both 2 and 3 by 3 to check.",
            ],
            "hints_hi": [
                "तुल्य भिन्न में अंश और हर दोनों को एक ही संख्या से गुणा किया जाता है।",
                "भिन्न बार लैब देखें: जब अंश और हर समान गुणक से बढ़ते हैं तो छायांकित भाग समान रहता है।",
                "3/2 व्युत्क्रम है, और 4/9 में अंश 2 से तथा हर 3 से गुणा हुआ है।",
                "2 और 3 दोनों को 3 से गुणा करके जाँचें।",
            ],
            "m_en": [
                "You multiplied the numerator by 2 but the denominator by 3—use the same multiplier for both.",
                "",
                "Swapping numerator and denominator gives the reciprocal, not an equivalent fraction.",
            ],
            "m_hi": [
                "यहाँ अंश को 2 से और हर को 3 से गुणा किया गया है—दोनों में समान गुणक रखें।",
                "",
                "अंश और हर को पलटने से व्युत्क्रम बनता है, तुल्य भिन्न नहीं।",
            ],
        },
        {
            "id": "G06-Q2",
            "en": "What is the sum of unlike fractions 2/3 + 3/4?",
            "hi": "असमान भिन्नों 2/3 + 3/4 का योग क्या है?",
            "options_en": ["5/7", "17/12", "6/12"],
            "options_hi": ["5/7", "17/12", "6/12"],
            "correct_index": 1,
            "hints_en": [
                "Unlike denominators must be converted to a common denominator first.",
                "Find LCM(3, 4) = 12 and visualize 12 equal grid parts on the scratchpad.",
                "Adding numerators and denominators directly (5/7) is a common trap; 6/12 only multiplies numerators.",
                "Rewrite 2/3 = 8/12 and 3/4 = 9/12, then add the numerators.",
            ],
            "hints_hi": [
                "असमान हरों को जोड़ने से पहले समान हर में बदलना आवश्यक है।",
                "3 और 4 का ल.स.प. (LCM) = 12 निकालें।",
                "अंश-अंश और हर-हर सीधे जोड़ना (5/7) गलत है।",
                "2/3 = 8/12 और 3/4 = 9/12 लिखकर अंश जोड़ें।",
            ],
            "m_en": [
                "Never add numerators and denominators directly when denominators differ.",
                "",
                "Remember to scale each numerator by the same factor used for its denominator.",
            ],
            "m_hi": [
                "असमान हर होने पर अंश और हर को सीधे नहीं जोड़ते।",
                "",
                "हर को 12 बनाने के लिए जिस संख्या से गुणा किया, अंश को भी उसी से गुणा करें।",
            ],
        },
        {
            "id": "G06-Q3",
            "en": "Simplify 48/60 to its lowest form.",
            "hi": "48/60 को इसके सरलतम रूप में लिखें।",
            "options_en": ["4/5", "8/12", "24/30"],
            "options_hi": ["4/5", "8/12", "24/30"],
            "correct_index": 0,
            "hints_en": [
                "Lowest form means numerator and denominator share no common factor > 1.",
                "Check if 8/12 or 24/30 can still be divided further.",
                "24 and 30 are both even; 8 and 12 are both divisible by 4.",
                "Divide both 48 and 60 by HCF(48, 60) = 12.",
            ],
            "hints_hi": [
                "सरलतम रूप में अंश और हर का म.स.प. (HCF) 1 होता है।",
                "जाँचें कि क्या 8/12 या 24/30 को और काटा जा सकता है।",
                "24 और 30 दोनों सम हैं; 8 और 12 दोनों 4 से विभाज्य हैं।",
                "48 और 60 दोनों को उनके HCF = 12 से भाग दें।",
            ],
            "m_en": [
                "",
                "This fraction is not yet in lowest form because both numbers still share a common factor.",
                "Dividing by 2 reduces the fraction, but further simplification is still possible.",
            ],
            "m_hi": [
                "",
                "यह अभी सरलतम रूप में नहीं है क्योंकि दोनों संख्याओं में उभयनिष्ठ गुणनखंड बाकी है।",
                "2 से भाग देने के बाद भी इसे और सरल किया जा सकता है।",
            ],
        },
    ],
    "NCERT-G07-PHY-CIRCUITS": [
        {
            "id": "G07-Q1",
            "en": "A bulb of resistance 1200 Ω is connected to a 220 V source. Which formula gives the current I?",
            "hi": "1200 Ω प्रतिरोध का बल्ब 220 V स्रोत से जुड़ा है। धारा I निकालने का सही सूत्र क्या है?",
            "options_en": ["I = V × R", "I = V / R", "I = R / V"],
            "options_hi": ["I = V × R", "I = V / R", "I = R / V"],
            "correct_index": 1,
            "hints_en": [
                "Recall Ohm's Law relating voltage, current, and resistance.",
                "Check the Circuit Lab formula badge: V = I × R.",
                "Multiplying V × R gives units of V·Ω, not Amperes.",
                "Rearrange V = I × R to isolate I on the left-hand side.",
            ],
            "hints_hi": [
                "वोल्टेज, धारा और प्रतिरोध को जोड़ने वाले ओम के नियम को याद करें।",
                "सर्किट लैब में V = I × R सूत्र देखें।",
                "V × R करने से एम्पियर मात्रक नहीं मिलता।",
                "V = I × R से I का मान निकालने के लिए पक्षांतर करें।",
            ],
            "m_en": [
                "Multiplying voltage by resistance does not isolate current in V = IR.",
                "",
                "Dividing R by V inverts the unit to 1/Ampere.",
            ],
            "m_hi": [
                "वोल्टेज और प्रतिरोध का गुणा करने से धारा नहीं मिलती।",
                "",
                "R को V से भाग देने पर मात्रक उल्टा हो जाता है।",
            ],
        },
        {
            "id": "G07-Q2",
            "en": "Why is Nichrome used in electric iron heating coils instead of copper?",
            "hi": "बिजली की इस्त्री के हीटिंग कॉइल में ताँबे के बजाय नाइक्रोम का उपयोग क्यों किया जाता है?",
            "options_en": ["Higher resistivity and does not oxidize easily", "Zero electrical resistance", "Lower melting point"],
            "options_hi": ["उच्च प्रतिरोधकता और आसानी से ऑक्सीकृत न होना", "शून्य विद्युत प्रतिरोध", "कम गलनांक"],
            "correct_index": 0,
            "hints_en": [
                "Joule heating depends on H = I²Rt.",
                "Higher resistance produces more heat for the same current.",
                "Zero resistance would produce zero heat; low melting point would melt the coil.",
                "Pick the property that combines high resistivity with high-temperature durability.",
            ],
            "hints_hi": [
                "जूल तापन H = I²Rt पर निर्भर करता है।",
                "उच्च प्रतिरोध से समान धारा पर अधिक ऊष्मा बनती है।",
                "शून्य प्रतिरोध से ऊष्मा नहीं बनेगी; कम गलनांक से तार पिघल जाएगा।",
                "उच्च प्रतिरोधकता और उच्च ताप सहनशीलता वाला विकल्प चुनें।",
            ],
            "m_en": [
                "",
                "If resistance were zero, H = I²Rt would also be zero and the iron would stay cold.",
                "A heating element must withstand red-hot temperatures without melting.",
            ],
            "m_hi": [
                "",
                "शून्य प्रतिरोध होने पर H = I²Rt भी शून्य होगा।",
                "हीटिंग कॉइल को बिना पिघले अत्यधिक ताप सहना होता है।",
            ],
        },
    ],
    "NCERT-G08-MATH-COMPARING-QUANTITIES": [
        {
            "id": "G08-Q1",
            "en": "An item is sold for ₹880 after a 12% discount on Marked Price (MP). What is the Marked Price?",
            "hi": "अंकित मूल्य (MP) पर 12% छूट के बाद एक वस्तु ₹880 में बेची जाती है। अंकित मूल्य क्या है?",
            "options_en": ["₹985.60", "₹1000", "₹774.40"],
            "options_hi": ["₹985.60", "₹1000", "₹774.40"],
            "correct_index": 1,
            "hints_en": [
                "Discount is always calculated on Marked Price, not on Sale Price.",
                "If 12% is discounted, the customer pays 88% of MP.",
                "Adding 12% of 880 gives ₹985.60, which applies the percentage to the wrong base.",
                "Solve 0.88 × MP = 880 on the scratchpad.",
            ],
            "hints_hi": [
                "बट्टा (छूट) हमेशा अंकित मूल्य पर निकाला जाता है, विक्रय मूल्य पर नहीं।",
                "12% छूट के बाद ग्राहक MP का 88% चुकाता है।",
                "880 में 12% जोड़ना गलत आधार पर प्रतिशत लगाना है।",
                "स्क्रैचपैड पर 0.88 × MP = 880 हल करें।",
            ],
            "m_en": [
                "Do not add 12% of the sale price; discount is a percentage of the original Marked Price.",
                "",
                "Sale price is already discounted, so the original Marked Price must be higher than ₹880.",
            ],
            "m_hi": [
                "विक्रय मूल्य का 12% न जोड़ें; छूट मूल अंकित मूल्य पर निकलती है।",
                "",
                "विक्रय मूल्य पहले से कम है, इसलिए अंकित मूल्य ₹880 से अधिक होगा।",
            ],
        },
        {
            "id": "G08-Q2",
            "en": "When ₹8000 is compounded half-yearly for 1 year at 16% p.a., what rate R and periods n are used in A = P(1 + R/100)^n?",
            "hi": "₹8000 पर 16% वार्षिक दर से 1 वर्ष के लिए छमाही चक्रवृद्धि ब्याज में R और n का मान क्या होगा?",
            "options_en": ["R = 16%, n = 1", "R = 8%, n = 2", "R = 8%, n = 1"],
            "options_hi": ["R = 16%, n = 1", "R = 8%, n = 2", "R = 8%, n = 1"],
            "correct_index": 1,
            "hints_en": [
                "Half-yearly compounding splits one year into two 6-month intervals.",
                "Watch the Compound Interest curve in the lab as compounding periods double.",
                "Annual rate 16% must be halved for each 6-month period.",
                "Halve the annual rate and double the number of years.",
            ],
            "hints_hi": [
                "छमाही संयोजन में 1 वर्ष दो 6-माही अवधियों में बँट जाता है।",
                "लैब में चक्रवृद्धि ब्याज वक्र देखें।",
                "प्रत्येक 6 महीने के लिए वार्षिक दर आधी हो जाती है।",
                "दर को आधा और समय अवधि को दोगुना करें।",
            ],
            "m_en": [
                "Those values apply to annual compounding, not half-yearly compounding.",
                "",
                "You halved the rate, but 1 year contains two half-year compounding intervals.",
            ],
            "m_hi": [
                "ये मान वार्षिक संयोजन के लिए हैं, छमाही के लिए नहीं।",
                "",
                "आपने दर आधी की, लेकिन 1 वर्ष में दो छमाही अवधियाँ होती हैं।",
            ],
        },
        {
            "id": "G08-Q3",
            "en": "A shop applies a 12% discount first and then adds 5% GST on the discounted price. Why is the net change not -7%?",
            "hi": "दुकान पहले 12% छूट देती है और फिर घटे मूल्य पर 5% GST लगाती है। कुल बदलाव -7% क्यों नहीं होता?",
            "options_en": ["GST applies on the discounted price, not Marked Price", "GST is subtracted instead of added", "Percentages cannot be multiplied"],
            "options_hi": ["GST घटे हुए मूल्य पर लगता है, अंकित मूल्य पर नहीं", "GST जोड़ा नहीं बल्कि घटाया जाता है", "प्रतिशत को गुणा नहीं किया जा सकता"],
            "correct_index": 0,
            "hints_en": [
                "Compare the base amount used for the 12% discount vs the 5% GST.",
                "Discount uses MP (100%), while GST uses 88% of MP.",
                "Because the bases differ, -12% + 5% is not valid.",
                "Identify which option explains the sequential base change.",
            ],
            "hints_hi": [
                "12% छूट और 5% GST के आधार मूल्य की तुलना करें।",
                "छूट MP (100%) पर और GST घटे मूल्य (88%) पर लगता है।",
                "आधार अलग होने से सीधा -12% + 5% लागू नहीं होता।",
                "उस विकल्प को चुनें जो क्रमिक आधार परिवर्तन बताता है।",
            ],
            "m_en": [
                "",
                "Tax (GST) is always added to the sale price, never subtracted.",
                "Successive percentage changes use multiplicative factors (0.88 × 1.05).",
            ],
            "m_hi": [
                "",
                "GST हमेशा विक्रय मूल्य में जोड़ा जाता है, घटाया नहीं जाता।",
                "क्रमिक प्रतिशत परिवर्तन गुणनात्मक कारकों से होते हैं।",
            ],
        },
    ],
    "NCERT-G09-BIO-HEART-3D": [
        {
            "id": "G09-Q1",
            "en": "Why is the wall of the Left Ventricle thicker than that of the Right Ventricle?",
            "hi": "बाएँ निलय (Left Ventricle) की दीवार दाएँ निलय की तुलना में अधिक मोटी क्यों होती है?",
            "options_en": ["It pumps blood at high pressure to the entire body", "It receives blood from the lungs", "It stores extra oxygen"],
            "options_hi": ["यह पूरे शरीर में उच्च दाब पर रक्त पंप करता है", "यह फेफड़ों से रक्त प्राप्त करता है", "यह अतिरिक्त ऑक्सीजन संग्रहित करता है"],
            "correct_index": 0,
            "hints_en": [
                "Compare the distance blood travels from the Right vs Left Ventricle.",
                "Right Ventricle pumps only to nearby lungs; Left Ventricle pumps to head and toes.",
                "Atria receive blood; ventricles pump blood out.",
                "Connect pumping distance and pressure to muscular wall thickness.",
            ],
            "hints_hi": [
                "दाएँ और बाएँ निलय से रक्त के जाने की दूरी की तुलना करें।",
                "दायाँ निलय केवल पास के फेफड़ों तक पंप करता है, जबकि बायाँ पूरे शरीर में।",
                "रक्त प्राप्त करने का कार्य आलिंद का है, निलय का नहीं।",
                "उच्च दाब और लंबी दूरी को पेशीय दीवार की मोटाई से जोड़ें।",
            ],
            "m_en": [
                "",
                "The Left Atrium receives oxygenated blood from the lungs; ventricles pump blood out.",
                "Heart chambers do not store oxygen; hemoglobin in RBCs carries oxygen.",
            ],
            "m_hi": [
                "",
                "फेफड़ों से रक्त बायाँ आलिंद प्राप्त करता है; निलय पंप करते हैं।",
                "हृदय कक्ष ऑक्सीजन संग्रहित नहीं करते।",
            ],
        },
        {
            "id": "G09-Q2",
            "en": "What is the primary role of tricuspid and bicuspid (mitral) valves in the heart?",
            "hi": "हृदय में त्रिवलन और द्विवलन (माइट्रल) कपाटों का मुख्य कार्य क्या है?",
            "options_en": ["Prevent backflow of blood", "Speed up heart rate", "Filter carbon dioxide"],
            "options_hi": ["रक्त के विपरीत प्रवाह को रोकना", "हृदय की धड़कन तेज़ करना", "कार्बन डाइऑक्साइड छानना"],
            "correct_index": 0,
            "hints_en": [
                "Think of one-way doors between atria and ventricles.",
                "When ventricles contract, blood must go forward into arteries, not backward.",
                "Pacemaker (SA node) controls heart rate, and lungs exchange CO2.",
                "Choose the mechanical function of one-way heart valves.",
            ],
            "hints_hi": [
                "आलिंद और निलय के बीच एकतरफा दरवाज़े की कल्पना करें।",
                "संकुचन के समय रक्त आगे धमनियों में जाना चाहिए, वापस नहीं।",
                "धड़कन की गति SA नोड नियंत्रित करता है और CO2 फेफड़ों में निकलती है।",
                "एकतरफा कपाट के यांत्रिक कार्य को चुनें।",
            ],
            "m_en": [
                "",
                "The sinoatrial (SA) node pacemaker regulates heart rate, not the valves.",
                "Gas exchange of CO2 occurs in lung alveoli, not at heart valves.",
            ],
            "m_hi": [
                "",
                "हृदय गति का नियंत्रण SA नोड करता है, कपाट नहीं।",
                "CO2 का विनिमय फेफड़ों की कूपिकाओं में होता है।",
            ],
        },
    ],
    "NCERT-G11-CHEM-BONDING": [
        {
            "id": "G11-Q1",
            "en": "Why is the H-O-H bond angle in H2O compressed to 104.5° instead of the tetrahedral 109.5°?",
            "hi": "H2O में H-O-H आबंध कोण चतुष्फलकीय 109.5° से घटकर 104.5° क्यों हो जाता है?",
            "options_en": ["Lone-pair–lone-pair repulsion is stronger than bond-pair repulsion", "Oxygen has sp2 hybridization", "Hydrogen atoms attract each other"],
            "options_hi": ["एकाकी युग्म प्रतिकर्षण आबंध युग्म प्रतिकर्षण से अधिक होता है", "ऑक्सीजन में sp2 संकरण होता है", "हाइड्रोजन परमाणु एक-दूसरे को आकर्षित करते हैं"],
            "correct_index": 0,
            "hints_en": [
                "Count the bonding pairs and lone pairs around Oxygen in H2O.",
                "Use the VSEPR slider in the Bonding Lab to compare CH4 (0 lp), NH3 (1 lp), and H2O (2 lp).",
                "Oxygen in H2O has 4 electron domains (sp3), not 3 (sp2).",
                "Apply VSEPR repulsion order: lp-lp > lp-bp > bp-bp.",
            ],
            "hints_hi": [
                "H2O में ऑक्सीजन के चारों ओर आबंध युग्म और एकाकी युग्म गिनें।",
                "बॉन्डिंग लैब स्लाइडर से CH4, NH3 और H2O के कोणों की तुलना करें।",
                "H2O में ऑक्सीजन के पास 4 इलेक्ट्रॉन युग्म (sp3) होते हैं, sp2 नहीं।",
                "VSEPR प्रतिकर्षण क्रम lp-lp > lp-bp > bp-bp लागू करें।",
            ],
            "m_en": [
                "",
                "Water has 2 bond pairs + 2 lone pairs (steric number 4), which is sp3 hybridized.",
                "Electron pairs repel each other; attraction between H atoms is not what closes the angle.",
            ],
            "m_hi": [
                "",
                "जल में 2 आबंध युग्म + 2 एकाकी युग्म (कुल 4) होते हैं, जो sp3 संकरण है।",
                "इलेक्ट्रॉन युग्मों के बीच प्रतिकर्षण कोण को कम करता है।",
            ],
        },
        {
            "id": "G11-Q2",
            "en": "What are the hybridization and geometry of SF6?",
            "hi": "SF6 का संकरण और ज्यामिति क्या है?",
            "options_en": ["sp3d2, Octahedral (90°)", "sp3, Tetrahedral (109.5°)", "sp2, Trigonal Planar (120°)"],
            "options_hi": ["sp3d2, अष्टफलकीय (90°)", "sp3, चतुष्फलकीय (109.5°)", "sp2, त्रिकोणीय समतलीय (120°)"],
            "correct_index": 0,
            "hints_en": [
                "Count how many sigma bonds Sulfur forms with 6 Fluorine atoms.",
                "Steric number = 6 requires 6 hybrid orbitals (1 s + 3 p + 2 d).",
                "sp3 has only 4 orbitals and sp2 has only 3 orbitals.",
                "Match steric number 6 with its symmetric 90° 3D geometry.",
            ],
            "hints_hi": [
                "सल्फर द्वारा 6 फ्लोरीन परमाणुओं के साथ बने सिग्मा आबंध गिनें।",
                "स्टेरिक संख्या 6 के लिए 6 संकर कक्षक (1 s + 3 p + 2 d) चाहिए।",
                "sp3 में केवल 4 और sp2 में केवल 3 कक्षक होते हैं।",
                "स्टेरिक संख्या 6 की सममित 90° 3D ज्यामिति चुनें।",
            ],
            "m_en": [
                "",
                "sp3 only accommodates 4 electron domains, whereas Sulfur in SF6 has 6 bond pairs.",
                "sp2 only accommodates 3 electron domains in a flat plane.",
            ],
            "m_hi": [
                "",
                "sp3 केवल 4 इलेक्ट्रॉन युग्मों के लिए है, जबकि SF6 में 6 आबंध युग्म हैं।",
                "sp2 केवल 3 इलेक्ट्रॉन युग्मों के लिए होता है।",
            ],
        },
    ],
    "NCERT-G12-PHY-ELECTROSTATICS": [
        {
            "id": "G12-Q1",
            "en": "A closed Gaussian sphere encloses charges +2 µC and -1 µC, while +5 µC sits outside. What charge determines the total electric flux Φ?",
            "hi": "एक बंद गॉसीय गोले के भीतर +2 µC और -1 µC आवेश हैं तथा बाहर +5 µC है। कुल विद्युत फ्लक्स Φ किस आवेश पर निर्भर करेगा?",
            "options_en": ["+1 µC (net enclosed charge)", "+6 µC (sum of all charges)", "+5 µC (outer charge only)"],
            "options_hi": ["+1 µC (कुल परिबद्ध आवेश)", "+6 µC (सभी आवेशों का योग)", "+5 µC (केवल बाहरी आवेश)"],
            "correct_index": 0,
            "hints_en": [
                "Apply Gauss's Law: Φ = q_enclosed / ε0.",
                "In the Electrostatics Lab, notice field lines from outside charges enter and exit equally.",
                "Outer charges contribute zero net flux through a closed surface.",
                "Compute the algebraic sum inside the sphere: (+2 µC) + (-1 µC).",
            ],
            "hints_hi": [
                "गॉस का नियम लागू करें: Φ = q_enclosed / ε0।",
                "इलेक्ट्रोस्टैटिक्स लैब में देखें कि बाहरी आवेश की क्षेत्र रेखाएँ जितना प्रवेश करती हैं उतना ही बाहर निकलती हैं।",
                "बाहरी आवेश बंद सतह से कुल फ्लक्स में शून्य योगदान देते हैं।",
                "गोले के भीतर के आवेशों का बीजगणितीय योग (+2 µC) + (-1 µC) निकालें।",
            ],
            "m_en": [
                "",
                "Charges outside the closed Gaussian surface contribute zero net electric flux.",
                "Only charges enclosed inside the Gaussian boundary contribute to net flux.",
            ],
            "m_hi": [
                "",
                "बंद गॉसीय सतह के बाहर स्थित आवेश कुल फ्लक्स में शून्य योगदान देते हैं।",
                "केवल गॉसीय सतह के भीतर परिबद्ध आवेश ही कुल फ्लक्स निर्धारित करते हैं।",
            ],
        },
        {
            "id": "G12-Q2",
            "en": "What is the electric field E at any point inside a uniformly charged hollow spherical conducting shell?",
            "hi": "एकसमान आवेशित खोखले चालक गोलीय कोश के भीतर किसी भी बिंदु पर विद्युत क्षेत्र E कितना होता है?",
            "options_en": ["Zero (E = 0)", "Infinite", "Maximum at the center"],
            "options_hi": ["शून्य (E = 0)", "अनंत", "केंद्र पर अधिकतम"],
            "correct_index": 0,
            "hints_en": [
                "Imagine a concentric Gaussian sphere drawn strictly inside the hollow shell.",
                "All excess charge on a conductor resides on its outer surface.",
                "If q_enclosed = 0 inside the inner Gaussian sphere, what does Gauss's Law give?",
                "Use ∮ E·dA = q_enclosed / ε0 with q_enclosed = 0.",
            ],
            "hints_hi": [
                "खोखले गोले के भीतर एक संकेंद्रित गॉसीय गोले की कल्पना करें।",
                "चालक पर संपूर्ण आवेश उसकी बाहरी सतह पर रहता है।",
                "यदि भीतरी गॉसीय गोले में q_enclosed = 0 है, तो गॉस का नियम क्या देता है?",
                "∮ E·dA = q_enclosed / ε0 में q_enclosed = 0 रखें।",
            ],
            "m_en": [
                "",
                "Electric field cannot be infinite where no point charge is enclosed.",
                "Because charge sits on the outer surface, symmetrical contributions cancel everywhere inside.",
            ],
            "m_hi": [
                "",
                "जहाँ कोई आवेश परिबद्ध नहीं है वहाँ क्षेत्र अनंत नहीं हो सकता।",
                "बाहरी सतह के आवेश के कारण भीतर हर बिंदु पर सममित क्षेत्र निरस्त हो जाता है।",
            ],
        },
        {
            "id": "G12-Q3",
            "en": "For a short electric dipole at distance r, what is the ratio of axial field E_axial to equatorial field E_eq?",
            "hi": "एक छोटे विद्युत द्विध्रुव से r दूरी पर अक्षीय क्षेत्र E_axial और विषुवतीय क्षेत्र E_eq का अनुपात क्या होता है?",
            "options_en": ["1 : 2", "2 : 1", "1 : 1"],
            "options_hi": ["1 : 2", "2 : 1", "1 : 1"],
            "correct_index": 1,
            "hints_en": [
                "Compare the far-field formulas for axial and equatorial points of a dipole.",
                "Recall E_axial = 2kp / r³ and E_eq = kp / r³.",
                "They are not equal; the axial field is stronger at the same distance r.",
                "Divide E_axial by E_eq.",
            ],
            "hints_hi": [
                "द्विध्रुव के अक्षीय और विषुवतीय बिंदुओं के सूत्रों की तुलना करें।",
                "E_axial = 2kp / r³ और E_eq = kp / r³ याद करें।",
                "दोनों बराबर नहीं होते; समान दूरी r पर अक्षीय क्षेत्र अधिक प्रबल होता है।",
                "E_axial को E_eq से भाग दें।",
            ],
            "m_en": [
                "You inverted the ratio; the axial field is stronger than the equatorial field.",
                "",
                "The axial formula carries an extra factor of 2 compared to the equatorial formula.",
            ],
            "m_hi": [
                "आपने अनुपात उल्टा कर दिया; अक्षीय क्षेत्र विषुवतीय क्षेत्र से अधिक प्रबल होता है।",
                "",
                "अक्षीय सूत्र में विषुवतीय सूत्र की तुलना में 2 का गुणक होता है।",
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
        items = []
        for q in CHAPTER_QA_BANK[cid]:
            item = dict(q)
            item["hint_en"] = q["hints_en"][0]
            item["hint_hi"] = q["hints_hi"][0]
            items.append(item)
        return items

    stage = resolve_nep_stage(grade)
    return [
        {
            "id": f"Q1-{stage}",
            "en": f"[Concept] In {topic} (Class {grade}), what happens when you increase the primary simulation parameter?",
            "hi": f"[अवधारणा] {topic} (कक्षा {grade}) में, जब आप मुख्य सिमुलेशन मान बढ़ाते हैं तो क्या होता है?",
            "options_en": ["System response scales predictably", "No physical or mathematical change", "External network required"],
            "options_hi": ["सिस्टम का परिणाम नियम के अनुसार बदलता है", "कोई परिवर्तन नहीं होता", "बाहरी इंटरनेट आवश्यक है"],
            "correct_index": 0,
            "hints_en": [
                "Observe the simulation readout as you move the slider.",
                "Compare values at slider 20 vs slider 80.",
                "Offline modules never require external network access.",
                "Select the option describing a predictable functional response.",
            ],
            "hints_hi": [
                "स्लाइडर हिलाते समय सिमुलेशन रीडआउट देखें।",
                "स्लाइडर 20 और 80 पर मानों की तुलना करें।",
                "ऑफ़लाइन मॉड्यूल को इंटरनेट की आवश्यकता नहीं होती।",
                "नियम के अनुसार बदलने वाला विकल्प चुनें।",
            ],
            "hint_en": "Adjust the simulation slider and watch the live readout.",
            "hint_hi": "सिमुलेशन स्लाइडर बदलें और लाइव रीडआउट देखें।",
            "m_en": ["", "Changing an active model parameter alters the output state.", "This simulation runs 100% offline."],
            "m_hi": ["", "मुख्य मान बदलने पर परिणाम अवश्य बदलता है।", "यह सिमुलेशन पूर्णतः ऑफ़लाइन चलता है।"],
        },
        {
            "id": f"Q2-{stage}",
            "en": f"[Application] Which offline tool lets you verify {topic} calculations step-by-step without internet?",
            "hi": f"[अनुप्रयोग] कौन-सा ऑफ़लाइन टूल आपको बिना इंटरनेट {topic} की गणना चरण-दर-चरण जाँचने देता है?",
            "options_en": ["Built-in Scratchpad & Simulation Lab", "Cloud-only API", "Disabled offline mode"],
            "options_hi": ["इन-बिल्ट स्क्रैचपैड और सिमुलेशन लैब", "केवल क्लाउड एपीआई", "ऑफ़लाइन मोड बंद"],
            "correct_index": 0,
            "hints_en": [
                "Look right below the simulation controls.",
                "Notice the Canvas2D drawing area labeled for finger/mouse steps.",
                "Cloud APIs require internet connectivity.",
                "Choose the built-in local interactive lab tool.",
            ],
            "hints_hi": [
                "सिमुलेशन नियंत्रण के ठीक नीचे देखें।",
                "Canvas2D ड्रॉइंग क्षेत्र का उपयोग करें।",
                "क्लाउड एपीआई के लिए इंटरनेट चाहिए।",
                "इन-बिल्ट लोकल टूल चुनें।",
            ],
            "hint_en": "Use the Canvas2D finger scratchpad right below the lab.",
            "hint_hi": "लैब के ठीक नीचे Canvas2D फ़िंगर स्क्रैचपैड का उपयोग करें।",
            "m_en": ["", "Cloud APIs are unavailable in offline rural centres.", "Offline mode is active by default."],
            "m_hi": ["", "ऑफ़लाइन केंद्रों में क्लाउड एपीआई उपलब्ध नहीं होता।", "ऑफ़लाइन मोड सक्रिय है।"],
        },
    ]
