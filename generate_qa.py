import os
import re
import json
import time
from google import genai
from google.genai import types

# Gemini API ક્લાયન્ટ સેટઅપ
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

TRACKER_FILE = "system/progress_tracker.json"

with open(TRACKER_FILE, "r", encoding="utf-8") as f:
    tracker = json.load(f)

if tracker.get("status") == "completed":
    print("🎉 ધોરણ 12 આર્ટસના તમામ વિષયોનું સંપૂર્ણ ઓટોમેશન પૂરું થઈ ગયું છે!", flush=True)
    exit(0)

# ---------------------------------------------------------
# ૧. ધોરણ 12 આર્ટસ સિલેબસ (નવા GSEB / NCERT અભ્યાસક્રમ મુજબ)
# ---------------------------------------------------------
syllabus = {
    12: [
        # --- ભાષાના વિષયો (વ્યાકરણ અને લેખન વિભાગ સહિત) ---
        {"name": "Gujarati", "guj_name": "ગુજરાતી (પ્રથમ ભાષા)", "chapters": 24, "is_language": True, "lang_type": "gu"},
        {"name": "English", "guj_name": "અંગ્રેજી (દ્વિતીય ભાષા - SL)", "chapters": 10, "is_language": True, "lang_type": "en"},
        {"name": "Sanskrit", "guj_name": "સંસ્કૃત", "chapters": 20, "is_language": True, "lang_type": "sa"},
        {"name": "Hindi", "guj_name": "હિન્દી (દ્વિતીય ભાષા - SL)", "chapters": 22, "is_language": True, "lang_type": "hi"},

        # --- મુખ્ય આર્ટસ વિષયો (Core Arts Subjects) ---
        {"name": "Economics", "guj_name": "અર્થશાસ્ત્ર", "chapters": 11, "is_language": False, "lang_type": "gu"},
        {"name": "Psychology", "guj_name": "મનોવિજ્ઞાન", "chapters": 10, "is_language": False, "lang_type": "gu"},
        {"name": "Sociology", "guj_name": "સમાજશાસ્ત્ર", "chapters": 10, "is_language": False, "lang_type": "gu"},
        {"name": "Philosophy", "guj_name": "તત્વજ્ઞાન", "chapters": 10, "is_language": False, "lang_type": "gu"},
        {"name": "Geography", "guj_name": "ભૂગોળ", "chapters": 13, "is_language": False, "lang_type": "gu"},
        {"name": "History", "guj_name": "ઇતિહાસ", "chapters": 15, "is_language": False, "lang_type": "gu"},
        {"name": "PoliticalScience", "guj_name": "રાજ્યશાસ્ત્ર", "chapters": 10, "is_language": False, "lang_type": "gu"},
        {"name": "Computer", "guj_name": "કમ્પ્યુટર અધ્યયન", "chapters": 13, "is_language": False, "lang_type": "gu"}
    ]
}

standards = [12]

# ---------------------------------------------------------
# ૨. પ્રશ્નોના પ્રકાર અને બોર્ડ મુજબ ટાર્ગેટ
# ---------------------------------------------------------
core_question_types = [
    {"id": "MCQ", "name": "બહુવિકલ્પી પ્રશ્નો (વિભાગ A - MCQs)", "marks": 1, "target_count": 45, "format": "mcq_array"},
    {"id": "Jodaka", "name": "જોડકાં જોડો", "marks": 2, "target_count": 15, "format": "jodaka_array"},
    {"id": "1_Mark", "name": "એક વાક્યમાં ઉત્તર (વિભાગ B)", "marks": 1, "target_count": 30, "format": "qa_object"},
    {"id": "2_Marks", "name": "ટૂંક જવાબી પ્રશ્નો (વિભાગ C)", "marks": 2, "target_count": 12, "format": "qa_object"},
    {"id": "3_Marks", "name": "મુદ્દાસર પ્રશ્નો (વિભાગ D)", "marks": 3, "target_count": 10, "format": "qa_object"},
    {"id": "4_Marks", "name": "વિસ્તૃત પ્રશ્નો (4 ગુણ)", "marks": 4, "target_count": 8, "format": "qa_object"},
    {"id": "5_Marks", "name": "નિબંધાત્મક / સવિસ્તર પ્રશ્નો (વિભાગ E - 5 ગુણ)", "marks": 5, "target_count": 6, "format": "qa_object"}
]

language_question_types = [
    {"id": "MCQ", "name": "બહુવિકલ્પી પ્રશ્નો (ગદ્ય-પદ્ય અને વ્યાકરણ MCQs)", "marks": 1, "target_count": 45, "format": "mcq_array"},
    {"id": "Jodaka", "name": "જોડકાં જોડો (કૃતિ-કર્તા, સાહિત્યપ્રકાર, પાત્રો)", "marks": 2, "target_count": 15, "format": "jodaka_array"},
    {"id": "1_Mark", "name": "એક વાક્યમાં ઉત્તર", "marks": 1, "target_count": 25, "format": "qa_object"},
    {"id": "2_Marks", "name": "ટૂંક જવાબી પ્રશ્નો / સસંદર્ભ સમજૂતી / અનુવાદ", "marks": 2, "target_count": 12, "format": "qa_object"},
    {"id": "3_Marks", "name": "મુદ્દાસર પ્રશ્નો / ટૂંક નોંધ", "marks": 3, "target_count": 8, "format": "qa_object"},
    {"id": "4_Marks", "name": "સવિસ્તર ઉત્તર / સમીક્ષાત્મક નોંધ", "marks": 4, "target_count": 6, "format": "qa_object"},
    {"id": "Grammar", "name": "વ્યાકરણ વિભાગ (સંપૂર્ણ સમજૂતી સાથે)", "marks": 1, "target_count": 30, "format": "qa_object"},
    {"id": "Writing", "name": "લેખન વિભાગ (નિબંધ, વિચારવિસ્તાર, અહેવાલ, પત્ર, સંક્ષેપીકરણ)", "marks": 4, "target_count": 5, "format": "qa_object"}
]

# હાલનું સ્ટેટસ મેળવવું
std_idx = tracker["current_std_index"]
sub_idx = tracker["current_subject_index"]
type_idx = tracker["current_type_index"]
ch_num = tracker["current_chapter"]

current_std = standards[std_idx]
current_subject = syllabus[current_std][sub_idx]
active_q_types = language_question_types if current_subject["is_language"] else core_question_types
current_q_type = active_q_types[type_idx]
max_chapters = current_subject["chapters"]

print(f"🚀 Generating {current_q_type['id']} | Std {current_std} Arts | {current_subject['name']} | Chapter {ch_num}...", flush=True)

# ---------------------------------------------------------
# ૩. ગુણભાર મુજબ ઊંડાણપૂર્વક લખાણના કડક નિયમો (Depth Rules)
# ---------------------------------------------------------
def get_depth_rules(q_type):
    q_id = q_type["id"]
    marks = q_type["marks"]

    if q_id == "Grammar":
        return """
        - દરેક વ્યાકરણ પ્રશ્નનો જવાબ માત્ર એક શબ્દમાં ન આપતા, તે નિયમ કેવી રીતે લાગુ પડ્યો તેની સ્પષ્ટ સમજૂતી આપો (જેમ કે અલંકાર/સમાસ/સંધિ કે Grammar Rule ની સમજ).
        - વિદ્યાર્થી એક વાર વાંચે તો તરત નિયમ સમજાઈ જાય તેવું લખાણ હોવું જોઈએ.
        """
    elif q_id == "Writing":
        return """
        - બોર્ડની પરીક્ષામાં પૂરા ગુણ મળે તેવું સંપૂર્ણ અને વિસ્તૃત લખાણ (નિબંધ/પત્ર/અહેવાલ/વિચારવિસ્તાર/Email/Speech/Report ના સાચા ફોર્મેટ સાથે) આપો.
        - ટૂંકાણ કે અધૂરું લખાણ બિલકુલ ચલાવી લેવામાં આવશે નહીં.
        """
    elif marks == 1:
        return """
        - જવાબ એકદમ સચોટ, સ્પષ્ટ અને પાઠ્યપુસ્તક આધારિત પૂરા વાક્યમાં આપો. જ્યાં જરૂરી હોય ત્યાં વર્ષ, વ્યાખ્યા કે મુખ્ય શબ્દ <b>બોલ્ડ</b> કરો.
        """
    elif marks == 2:
        return """
        - જવાબ સાવ 1-2 લીટીમાં ન લખવો. ઓછામાં ઓછા **3 થી 4 સ્પષ્ટ મુદ્દા (Bullet Points)** અથવા 60 થી 90 શબ્દોમાં સમજૂતી આપો.
        - મુખ્ય શબ્દોને <b>બોલ્ડ</b> કરો અને શક્ય હોય ત્યાં 1 સચોટ ઉદાહરણ આપો.
        """
    elif marks == 3:
        return """
        - જવાબ એકદમ મુદ્દાસર અને ઊંડાણપૂર્વક (130 થી 180 શબ્દોમાં) હોવો જોઈએ.
        - સ્ટ્રક્ચર: (1) ટૂંકી પ્રસ્તાવના/અર્થ, (2) <b>5 થી 6 વિગતવાર મુદ્દાઓ</b> (દરેક મુદ્દાનું શીર્ષક બોલ્ડ કરીને 2-3 વાક્યમાં સમજૂતી), (3) ઉદાહરણ અને ટૂંકો નિષ્કર્ષ.
        """
    else:  # 4 Marks and 5 Marks
        return f"""
        - આ **{marks} ગુણનો બોર્ડનો વિસ્તૃત પ્રશ્ન** છે! જવાબ ક્યારેય ટૂંકો ન હોવો જોઈએ — ઓછામાં ઓછા **250 થી 400+ શબ્દોમાં** સંપૂર્ણ ઊંડાણપૂર્વક લખાણ આપો.
        - ફરજિયાત બોર્ડ સ્ટ્રક્ચર (HTML `<p>`, `<ul>`, `<li>`, `<b>` નો ઉપયોગ કરીને):
          1. <b>પ્રસ્તાવના / અર્થ અને વ્યાખ્યા:</b> વિષયની સ્પષ્ટ ભૂમિકા અને વિદ્વાન/શાસ્ત્રીની વ્યાખ્યા (જ્યાં લાગુ પડે).
          2. <b>મુખ્ય મુદ્દાઓની ઊંડાણપૂર્વક સમજૂતી:</b> ઓછામાં ઓછા **6 થી 8 મુખ્ય મુદ્દાઓ** (દરેક મુદ્દાનું બોલ્ડ હેડિંગ અને નીચે 3-4 વાક્યોમાં ઊંડાણપૂર્વક વિશ્લેષણ, આંકડાકીય માહિતી, સાલવારી કે પાઠ્યપુસ્તકના ઉદાહરણો સાથે).
          3. <b>ઉપસંહાર / નિષ્કર્ષ:</b> જવાબનો સચોટ સારાંશ.
        - વિદ્યાર્થી આ જવાબ એક જ વાર વાંચે તો આખો કોન્સેપ્ટ 100% સમજાઈ જાય અને પરીક્ષામાં પૂરા {marks} માંથી {marks} ગુણ આવે તેવી ગુણવત્તા હોવી જોઈએ.
        - શોર્ટકટ ટ્રીકમાં આ તમામ 6-8 મુખ્ય મુદ્દાના નામ યાદ રાખવાની **'માસ્ટર ચાવી' (Mnemonic / સૂત્ર)** ફરજિયાત બનાવીને આપો.
        """

# ---------------------------------------------------------
# ૪. ભાષા અને વિષય મુજબ ખાસ સૂચનાઓ
# ---------------------------------------------------------
def get_language_instructions(subject, q_type_id):
    lang = subject["lang_type"]
    if not subject["is_language"]:
        return "તમામ પ્રશ્નો અને જવાબો શુદ્ધ ગુજરાતી ભાષામાં અને GSEB ધોરણ 12 આર્ટસના નવા પાઠ્યપુસ્તક મુજબ એકદમ સચોટ હોવા જોઈએ."

    if lang == "gu":
        extra = ""
        if q_type_id == "Grammar":
            extra = "ધોરણ 12 ગુજરાતી વ્યાકરણ: સમાનાર્થી, વિરુદ્ધાર્થી, સાચી જોડણી, સંધિ, સમાસ, અલંકાર, છંદ, કૃદંત, નિપાત, પદક્રમ-પદસંવાદ, રૂઢિપ્રયોગ, કહેવત, શબ્દસમૂહ અને વાક્યરૂપાંતરના ઊંડાણપૂર્વક પ્રશ્નો બનાવો."
        elif q_type_id == "Writing":
            extra = "ધોરણ 12 બોર્ડ લેખન: સંક્ષેપીકરણ, વિચારવિસ્તાર, અહેવાલ લેખન, અરજી/પત્રલેખન, ગદ્ય/પદ્ય સમીક્ષા અને નિબંધ લેખનના સંપૂર્ણ બોર્ડ-લેવલ નમૂના બનાવો."
        return f"ગુજરાતી (પ્રથમ ભાષા - ધોરણ 12) ની શુદ્ધ જોડણી, સાહિત્યિક ભાષા અને કૃતિ-કર્તાની ચોકસાઈ સાથે પ્રશ્નો બનાવો. {extra}"

    elif lang == "en":
        extra = ""
        if q_type_id == "Grammar":
            extra = "GSEB Std 12 SL Grammar: Language Functions (Showing Contrast, Condition, Purpose, Comparison, Habitual Past, etc.), Indirect Speech, Synthesis/Combining Sentences, Editing, Do as Directed (Voice, Tense, Degree), Nearest Meaning."
        elif q_type_id == "Writing":
            extra = "GSEB Std 12 SL Writing: Essay Writing, Speech Writing, Application Writing (Job Application), Email Writing, Report Writing, and Information Transfer."
        return f"Questions, options, and main answers MUST be in clear, accurate English (GSEB Std 12 SL Unit {ch_num}). Add brief Gujarati clarity/shortcut tricks at the bottom so Gujarati-medium students understand effortlessly. {extra}"

    elif lang == "sa":
        extra = ""
        if q_type_id == "Grammar":
            extra = "ધોરણ 12 સંસ્કૃત વ્યાકરણ: સંધિ, સમાસ, વિભક્તિ પરિચય, કૃદંત, અલંકાર, છંદ, ન્યાય પરિચય અને સંસ્કૃત સાહિત્યનો ઇતિહાસ."
        elif q_type_id == "Writing":
            extra = "શ્લોકપૂર્તિ, અર્થવિસ્તાર, સમીક્ષાત્મક નોંધ, સંસ્કૃત નાટ્યખંડ/ગદ્યખંડનો ગુજરાતી અનુવાદ અને વિવરણાત્મક નોંધ."
        return f"સંસ્કૃત શ્લોકો અને શબ્દો શુદ્ધ દેવનાગરી લિપિમાં લખવા અને સમજૂતી, અનુવાદ તથા વિશ્લેષણ શુદ્ધ ગુજરાતીમાં ઊંડાણપૂર્વક આપવું. {extra}"

    elif lang == "hi":
        extra = ""
        if q_type_id == "Grammar":
            extra = "कक्षा 12 हिन्दी व्याकरण: पर्यायवाची, विलोम, मुहावरे, कहावतें, संधि, समास, शब्दसमूह, वाक्य शुद्धि, अलंकार एवं रस की विस्तृत व्याख्या सहित प्रश्न बनाएं।"
        elif q_type_id == "Writing":
            extra = "भावार्थ स्पष्टीकरण, टिप्पणी लेखन, पत्र लेखन, संक्षेपीकरण, कहानी लेखन और विस्तृत निबंध लेखन।"
        return f"सभी प्रश्न और विस्तृत उत्तर शुद्ध हिन्दी (देवनागरी लिपि) में GSEB कक्षा 12 (SL) के अनुसार होने चाहिए। {extra}"

    return ""

lang_rules = get_language_instructions(current_subject, current_q_type["id"])
depth_rules = get_depth_rules(current_q_type)

# ---------------------------------------------------------
# ૫. ફોર્મેટ મુજબ ડાયનેમિક પ્રોમ્પ્ટ (MCQ, Jodaka, અને Deep QA)
# ---------------------------------------------------------
if current_q_type["format"] == "mcq_array":
    prompt = f"""
તમે ગુજરાત બોર્ડ (GSEB) ધોરણ 12 આર્ટસના સીનિયર બોર્ડ પેપર-સેટર છો.
વિષય: {current_subject['guj_name']} ({current_subject['name']})
પ્રકરણ/યુનિટ નંબર: {ch_num} (હાલના નવા GSEB / NCERT અભ્યાસક્રમ મુજબ)
પ્રશ્ન પ્રકાર: {current_q_type['name']}

કડક નિયમો:
1. વિષય શુદ્ધતા (100% ISOLATION): માત્ર '{current_subject['guj_name']}' ના પ્રકરણ {ch_num} ના જ બોર્ડ-લેવલ પ્રશ્નો હોવા જોઈએ. બીજા વિષય કે પ્રકરણનું મિશ્રણ બિલકુલ ન કરવું.
2. સંખ્યા અને ગુણવત્તા: કુલ {current_q_type['target_count']} જેટલા અગત્યના, બોર્ડ પરીક્ષાલક્ષી અને અલગ-અલગ ટોપિકને આવરી લેતા MCQs બનાવો (રિપીટ પ્રશ્નો ન હોવા જોઈએ).
3. {lang_rules}
4. `options` માં ફરજિયાત બરાબર 4 વિકલ્પો હોવા જોઈએ અને `ans` માં સાચા વિકલ્પનો ઇન્ડેક્સ (0, 1, 2, અથવા 3) 100% ચોકસાઈ સાથે ચકાસીને લખવો.

STRICT JSON ARRAY FORMAT (માત્ર નીચે મુજબનો શુદ્ધ JSON Array આપવો):
[
  {{
    "chapter": {ch_num},
    "q": "અહીં પ્રશ્ન લખવો?",
    "options": ["વિકલ્પ 1", "વિકલ્પ 2", "વિકલ્પ 3", "વિકલ્પ 4"],
    "ans": 0
  }}
]
"""

elif current_q_type["format"] == "jodaka_array":
    prompt = f"""
તમે ગુજરાત બોર્ડ (GSEB) ધોરણ 12 આર્ટસના સીનિયર બોર્ડ પેપર-સેટર છો.
વિષય: {current_subject['guj_name']} ({current_subject['name']})
પ્રકરણ/યુનિટ નંબર: {ch_num} (હાલના નવા GSEB / NCERT અભ્યાસક્રમ મુજબ)
પ્રશ્ન પ્રકાર: {current_q_type['name']}

કડક નિયમો:
1. વિષય શુદ્ધતા: 100% માત્ર '{current_subject['guj_name']}' ના પ્રકરણ {ch_num} ના જ મહત્વના જોડકાં (વ્યાખ્યા-વિદ્વાન, સાલ-ઘટના, કૃતિ-કર્તા, સિદ્ધાંત-ઉદાહરણ વગેરે) હોવા જોઈએ.
2. સંખ્યા: કુલ {current_q_type['target_count']} જેટલા અલગ-અલગ અને પરીક્ષાલક્ષી જોડકાંના સેટ બનાવો.
3. {lang_rules}
4. દરેક જોડકામાં `colA` માં 2 વિગતો "(1) ...", "(2) ..." અને `colB` માં 3 વિકલ્પો "(a) ...", "(b) ...", "(c) ..." (એક વધારાનો વિકલ્પ) આપવા.
5. `ans` માં સાચી જોડ "(1) - (b), (2) - (a)" મુજબ જ લખવી અને બે વાર વેરિફાય કરવી કે જોડ 100% સાચી છે.

STRICT JSON ARRAY FORMAT (માત્ર નીચે મુજબનો શુદ્ધ JSON Array આપવો):
[
  {{
    "chapter": {ch_num},
    "marks": 2,
    "q": "નીચેના જોડકાં યોગ્ય રીતે જોડો:",
    "colA": ["(1) વિગત 1", "(2) વિગત 2"],
    "colB": ["(a) જવાબ 1", "(b) જવાબ 2", "(c) વધારાનો વિકલ્પ"],
    "ans": "(1) - (b), (2) - (a)"
  }}
]
"""

else:
    prompt = f"""
તમે ગુજરાત બોર્ડ (GSEB) ધોરણ 12 આર્ટસના સીનિયર એક્સપર્ટ શિક્ષક અને બોર્ડ પેપર-સેટર છો.
વિષય: {current_subject['guj_name']} ({current_subject['name']})
પ્રકરણ/યુનિટ નંબર: {ch_num} (હાલના નવા GSEB / NCERT અભ્યાસક્રમ મુજબ)
પ્રશ્ન પ્રકાર: {current_q_type['name']} ({current_q_type['marks']} ગુણ)

અત્યંત કડક નિયમો (DEEP CONCEPTUAL CLARITY & POINT-TO-POINT QUALITY):
1. 🛑 વિષયની 100% શુદ્ધતા: આ ફાઈલ માત્ર ધોરણ 12 '{current_subject['guj_name']}' ના પ્રકરણ {ch_num} માટે જ છે. બીજા કોઈ વિષય કે પ્રકરણના પ્રશ્નો બિલકુલ ન લેવા.
2. 📏 ગુણભાર મુજબ ઊંડાણપૂર્વક લખાણ (સાવ શોર્ટમાં બિલકુલ નહીં):
{depth_rules}
3. 🎯 પ્રશ્નોની સંખ્યા: કુલ {current_q_type['target_count']} જેટલા સૌથી મહત્વના (IMP / બોર્ડમાં પૂછાય તેવા) પ્રશ્નો બનાવો. ગુણવત્તા અને ઊંડાણ સાથે કોઈ સમાધાન ન કરવું.
4. 🗣️ ભાષાના નિયમો: {lang_rules}
5. 💡 શોર્ટકટ ટ્રીક (માસ્ટર ચાવી): દરેક જવાબના અંતે વિદ્યાર્થીને આખો જવાબ અને તેના મુદ્દાઓ કાયમ માટે યાદ રહી જાય તેવી '💡 નિતેશ સરની શોર્ટકટ ટ્રીક (NJ Classes)' ફરજિયાત આપવી.
6. 💻 HTML અને JSON શુદ્ધતા: `answer` ની અંદર HTML એટ્રિબ્યુટ્સમાં માત્ર સિંગલ ક્વોટ ('...') જ વાપરવા, જેથી JSON ક્યારેય તૂટે નહીં. મુદ્દાઓ માટે `<ul><li>...</li></ul>` અને મુખ્ય હેડિંગ માટે `<b>...</b>` નો વ્યવસ્થિત ઉપયોગ કરવો.

STRICT JSON OBJECT FORMAT (માત્ર નીચે મુજબનો શુદ્ધ JSON Object આપવો):
{{
  "chapterName": "પ્રકરણ {ch_num}",
  "chapterTitle": "ધોરણ 12 {current_subject['guj_name']} પ્રકરણ {ch_num} નું સાચું અને પૂરું નામ",
  "questionType": "{current_q_type['name']}",
  "qa_list": [
    {{
      "questionNumber": "પ્રશ્ન 1",
      "question": "અહીં બોર્ડ-લેવલ પ્રશ્ન લખવો...",
      "answer": "<div style='background-color:#f0f8ff; padding:16px; border-left:5px solid #16a085; border-radius:8px; line-height:1.7;'><p><strong>પ્રસ્તાવના / અર્થ:</strong> અહીં સ્પષ્ટ સમજૂતી...</p><ul><li><b>મુદ્દો 1:</b> ઊંડાણપૂર્વક સમજૂતી...</li><li><b>મુદ્દો 2:</b> ઊંડાણપૂર્વક સમજૂતી...</li></ul><p><strong>ઉપસંહાર:</strong> ટૂંકો નિષ્કર્ષ...</p><hr><p style='color:#d32f2f; font-weight:bold;'>💡 નિતેશ સરની શોર્ટકટ ટ્રીક (NJ Classes): અહીં મુદ્દાઓ યાદ રાખવાની માસ્ટર ચાવી લખવી...</p></div>"
    }}
  ]
}}
"""

# ---------------------------------------------------------
# ૬. ઓટો-મોડલ ડિસ્કવરી અને ફોલબેક (જૂનું મોડલ બંધ થાય તો ઓટો શિફ્ટ)
# ---------------------------------------------------------
def get_live_models():
    excluded = [
        "video", "audio", "tts", "vision", "image", "imagen", "veo",
        "lyria", "embedding", "aqa", "learnlm", "gemini-1.0", "gemini-1.5", "gemma"
    ]
    live_models = []
    try:
        for model in client.models.list():
            actions = getattr(model, "supported_actions", []) or []
            if "generateContent" in actions:
                m_name = model.name
                low = m_name.lower()
                if "gemini" in low and not any(w in low for w in excluded):
                    live_models.append(m_name)
    except Exception as e:
        print(f"⚠️ મોડલ લિસ્ટ લાવવામાં ભૂલ: {e}", flush=True)

    # નવું વર્ઝન પહેલા, Stable ને Preview પહેલા, અને Flash/Pro ને પ્રાથમિકતા
    def model_rank(name):
        low = name.lower()
        match = re.search(r"gemini-(\d+(?:\.\d+)?)", low)
        version = float(match.group(1)) if match else 0.0
        is_stable = 1 if not any(x in low for x in ["exp", "preview", "experimental"]) else 0
        is_flash = 1 if ("flash" in low and "lite" not in low) else (0.7 if "pro" in low else 0.3)
        return (-version, -is_stable, -is_flash, low)

    live_models.sort(key=model_rank)

    # બેકઅપ મોડલ્સ (જો લિસ્ટ API માં કોઈ ખામી આવે)
    fallback_models = ["gemini-2.5-flash", "gemini-2.5-pro", "gemini-2.0-flash"]
    for fb in fallback_models:
        if not any(fb in m for m in live_models):
            live_models.append(fb)

    return live_models

# ---------------------------------------------------------
# ૭. સખત JSON અને ફોર્મેટ વેરિફિકેશન (Zero Error Guarantee)
# ---------------------------------------------------------
def extract_json_text(raw_text, is_array):
    text = raw_text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\n?", "", text)
        text = re.sub(r"\n?```$", "", text).strip()
    start_char, end_char = ("[", "]") if is_array else ("{", "}")
    if start_char in text and end_char in text:
        text = text[text.find(start_char) : text.rfind(end_char) + 1]
    return text

def verify_and_clean_data(data, fmt, chapter_num, q_type):
    if fmt == "mcq_array":
        if not isinstance(data, list) or len(data) == 0:
            raise ValueError("MCQ ડેટા ખાલી છે અથવા Array નથી.")
        cleaned = []
        for item in data:
            if not isinstance(item, dict):
                continue
            q = str(item.get("q", "")).strip()
            options = item.get("options", [])
            ans = item.get("ans")
            if q and isinstance(options, list) and len(options) == 4 and isinstance(ans, int) and 0 <= ans <= 3:
                cleaned.append({
                    "chapter": int(chapter_num),
                    "q": q,
                    "options": [str(opt).strip() for opt in options],
                    "ans": ans
                })
        if len(cleaned) < 5:
            raise ValueError(f"પૂરતા વેલિડ MCQs મળ્યા નથી (માત્ર {len(cleaned)} મળ્યા).")
        return cleaned

    elif fmt == "jodaka_array":
        if not isinstance(data, list) or len(data) == 0:
            raise ValueError("Jodaka ડેટા ખાલી છે અથવા Array નથી.")
        cleaned = []
        for item in data:
            if not isinstance(item, dict):
                continue
            q = str(item.get("q", "નીચેના જોડકાં યોગ્ય રીતે જોડો:")).strip()
            colA = item.get("colA", [])
            colB = item.get("colB", [])
            ans = str(item.get("ans", "")).strip()
            marks = int(item.get("marks", 2))
            if isinstance(colA, list) and len(colA) >= 2 and isinstance(colB, list) and len(colB) >= 2 and ans:
                cleaned.append({
                    "chapter": int(chapter_num),
                    "marks": marks,
                    "q": q,
                    "colA": [str(x).strip() for x in colA],
                    "colB": [str(x).strip() for x in colB],
                    "ans": ans
                })
        if len(cleaned) < 2:
            raise ValueError(f"પૂરતા વેલિડ જોડકાં મળ્યા નથી (માત્ર {len(cleaned)} મળ્યા).")
        return cleaned

    else:
        if not isinstance(data, dict) or "qa_list" not in data or not isinstance(data["qa_list"], list):
            raise ValueError("QA Object ફોર્મેટ ખોટું છે.")
        valid_qa = []
        for idx, qa in enumerate(data["qa_list"], start=1):
            if isinstance(qa, dict):
                q_text = str(qa.get("question", "")).strip()
                a_text = str(qa.get("answer", "")).strip()
                if q_text and a_text:
                    valid_qa.append({
                        "questionNumber": str(qa.get("questionNumber", f"પ્રશ્ન {idx}")).strip(),
                        "question": q_text,
                        "answer": a_text
                    })
        if len(valid_qa) == 0:
            raise ValueError("qa_list ખાલી છે.")
        return {
            "chapterName": str(data.get("chapterName", f"પ્રકરણ {chapter_num}")).strip(),
            "chapterTitle": str(data.get("chapterTitle", f"પ્રકરણ {chapter_num}")).strip(),
            "questionType": str(data.get("questionType", q_type["name"])).strip(),
            "qa_list": valid_qa
        }

# ---------------------------------------------------------
# ૮. API કોલ અને ઓટો-શિફ્ટ લૂપ (લાંબા ઉત્તરો માટે હાઈ ટોકન સપોર્ટ સાથે)
# ---------------------------------------------------------
models_to_try = get_live_models()
print(f"🔍 ઉપલબ્ધ લાઈવ મોડલ્સ (પ્રાથમિકતા મુજબ): {models_to_try[:6]}", flush=True)

verified_data = None
is_array_fmt = current_q_type["format"] in ("mcq_array", "jodaka_array")

for m in models_to_try[:8]:
    try:
        print(f"⏳ પ્રયાસ ચાલુ છે: {m} ...", flush=True)
        response = client.models.generate_content(
            model=m,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.35
            )
        )
        raw_text = extract_json_text(response.text, is_array_fmt)
        parsed_json = json.loads(raw_text)
        verified_data = verify_and_clean_data(parsed_json, current_q_type["format"], ch_num, current_q_type)
        print(f"✅ સફળતા! {m} દ્વારા ઊંડાણપૂર્વક ડેટા બનીને 100% વેરિફાય થઈ ગયો છે.", flush=True)
        break
    except Exception as e:
        print(f"❌ {m} ફેલ થયું (આગળના મોડલ પર ઓટો શિફ્ટ...). કારણ: {e}", flush=True)
        time.sleep(2)

if verified_data is None:
    print("🚨 ઉપલબ્ધ બધા જ મોડલ્સ ફેલ થયા છે. આગામી રનમાં ફરી પ્રયાસ થશે.", flush=True)
    exit(1)

# ---------------------------------------------------------
# ૯. 100% વેલિડ JavaScript (.js) ફાઈલ સેવ કરવાનું લોજીક
# ---------------------------------------------------------
folder_path = f"Std{current_std}_Arts/{current_subject['name']}"
os.makedirs(folder_path, exist_ok=True)

q_id = current_q_type["id"]
var_name = f"Std{current_std}_{current_subject['name']}_{q_id}"
file_path = f"{folder_path}/{current_subject['name']}_{q_id}.js"

if is_array_fmt:
    existing_items = []
    if os.path.exists(file_path):
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
        if "[" in content and "]" in content:
            try:
                existing_items = json.loads(content[content.find("[") : content.rfind("]") + 1])
            except Exception:
                existing_items = []

    # આ જ પ્રકરણનો જૂનો ડેટા હોય તો હટાવી નવો ઉમેરવો (Duplicate અટકાવવા)
    existing_items = [x for x in existing_items if x.get("chapter") != ch_num]
    existing_items.extend(verified_data)

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(f"var {var_name} = [\n")
        for i, item in enumerate(existing_items):
            comma = "," if i < len(existing_items) - 1 else ""
            if current_q_type["format"] == "mcq_array":
                # સ્ક્રીનશોટ મુજબ સિંગલ-લાઈન MCQ ફોર્મેટ
                f.write(f"  {json.dumps(item, ensure_ascii=False)}{comma}\n")
            else:
                # સ્ક્રીનશોટ મુજબ સ્વચ્છ જોડકાં ફોર્મેટ
                f.write("  {\n")
                f.write(f'    "chapter": {item["chapter"]}, "marks": {item["marks"]},\n')
                f.write(f'    "q": {json.dumps(item["q"], ensure_ascii=False)},\n')
                f.write(f'    "colA": {json.dumps(item["colA"], ensure_ascii=False)},\n')
                f.write(f'    "colB": {json.dumps(item["colB"], ensure_ascii=False)},\n')
                f.write(f'    "ans": {json.dumps(item["ans"], ensure_ascii=False)}\n')
                f.write(f"  }}{comma}\n")
        f.write("];\n")

else:
    existing_obj = {}
    if os.path.exists(file_path):
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
        if "{" in content and "}" in content:
            try:
                existing_obj = json.loads(content[content.find("{") : content.rfind("}") + 1])
            except Exception:
                existing_obj = {}

    existing_obj[str(ch_num)] = verified_data

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(f"var {var_name} = " + json.dumps(existing_obj, ensure_ascii=False, indent=2) + ";\n")

print(f"💾 ફાઈલ 100% વેલિડ ફોર્મેટમાં સેવ થઈ ગઈ: {file_path}", flush=True)

# ---------------------------------------------------------
# ૧૦. ટ્રાન્ઝિશન લોજીક (પ્રકરણ -> પ્રશ્ન પ્રકાર -> વિષય -> ધોરણ)
# ---------------------------------------------------------
tracker["current_chapter"] += 1

if tracker["current_chapter"] > max_chapters:
    tracker["current_chapter"] = 1
    tracker["current_type_index"] += 1

    if tracker["current_type_index"] >= len(active_q_types):
        tracker["current_type_index"] = 0
        tracker["current_subject_index"] += 1

        if tracker["current_subject_index"] >= len(syllabus[current_std]):
            tracker["current_subject_index"] = 0
            tracker["current_std_index"] += 1

            if tracker["current_std_index"] >= len(standards):
                tracker["status"] = "completed"
                tracker["current_std_index"] -= 1

with open(TRACKER_FILE, "w", encoding="utf-8") as f:
    json.dump(tracker, f, indent=4)

print("🎯 Progress Tracker સફળતાપૂર્વક અપડેટ થઈ ગયું છે!", flush=True)
