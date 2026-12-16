import json
from datetime import datetime
from io import BytesIO

import streamlit as st
from google import genai
from google.genai import types
from pypdf import PdfReader

st.set_page_config(page_title="Examify AI", page_icon="🎓", layout="wide")

# ---------- Session state ----------
DEFAULTS = {
    "language": "English",
    "page": "Home",
    "study_text": "",
    "source_name": "",
    "questions": [],
    "answers": {},
    "submitted": False,
    "history": [],
    "question_count": 10,
    "question_type": "Mixed",
    "difficulty": "Medium",
    "question_language": "Same as content",
}
for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value

AR = st.session_state.language == "العربية"


def t(en, ar):
    return ar if AR else en


# ---------- Appearance ----------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800&family=Inter:wght@400;600;700;800&display=swap');
html, body, [class*="css"] {font-family:Inter,Cairo,sans-serif}
.stApp {background:linear-gradient(135deg,#f7f8ff,#eef1ff 60%,#f8f4ff)}
section[data-testid="stSidebar"] {background:linear-gradient(180deg,#101044,#17175b)}
section[data-testid="stSidebar"] * {color:white!important}
.hero {background:linear-gradient(110deg,#fff,#f2efff 60%,#dfeeff);border:1px solid #e6e2ff;border-radius:24px;padding:28px;margin-bottom:20px}
.hero h1 {color:#171443;font-weight:800}
.hero span {color:#6515e8}
div.stButton>button {border:0;border-radius:13px;background:linear-gradient(90deg,#6415e8,#3d43ed);color:white;font-weight:700}
div.stButton>button:hover {color:white;filter:brightness(1.08)}
</style>
""", unsafe_allow_html=True)

# ---------- Navigation ----------
PAGES = ["Home", "Create Quiz", "Quiz Settings", "Take Quiz", "Results", "History"]
AR_PAGES = ["الرئيسية", "إنشاء اختبار", "إعدادات الاختبار", "حل الاختبار", "النتائج", "السجل"]

with st.sidebar:
    st.markdown(
        "<div style='text-align:center;padding:18px 0'>"
        "<div style='font-size:48px'>📘✨</div>"
        "<div style='font-size:27px;font-weight:800'>Examify "
        "<span style='color:#b18aff'>AI</span></div>"
        "<i>Turn Learning into Testing.</i></div>",
        unsafe_allow_html=True,
    )
    current_pages = AR_PAGES if AR else PAGES
    current_page = AR_PAGES[PAGES.index(st.session_state.page)] if AR else st.session_state.page
    chosen = st.radio(
        t("Navigation", "التنقل"),
        current_pages,
        index=current_pages.index(current_page),
    )
    st.session_state.page = PAGES[(AR_PAGES if AR else PAGES).index(chosen)]
    st.divider()
    language = st.radio(
        "Language / اللغة",
        ["English", "العربية"],
        index=0 if not AR else 1,
        horizontal=True,
    )
    if language != st.session_state.language:
        st.session_state.language = language
        st.rerun()
    st.caption("Examify AI • Student Workspace")


# ---------- PDF extraction ----------
def extract_pdf(uploaded_file):
    reader = PdfReader(BytesIO(uploaded_file.getvalue()))
    text = "\n".join((page.extract_text() or "") for page in reader.pages).strip()
    if not text:
        raise ValueError(t(
            "No selectable text was found. This may be a scanned PDF; OCR is not included yet.",
            "لم يتم العثور على نص قابل للاستخراج. قد يكون PDF ممسوحاً ضوئياً؛ ميزة OCR غير مضافة بعد."
        ))
    return text[:24000]


# ---------- Gemini question generation ----------
def generate_questions(material, count, kind, difficulty, language):
    try:
        api_key = st.secrets.get("GEMINI_API_KEY", "")
    except Exception:
        api_key = ""

    if not api_key:
        st.error(t(
            "Gemini API key is missing. Add GEMINI_API_KEY in Streamlit → App settings → Secrets.",
            "مفتاح Gemini غير موجود. أضف GEMINI_API_KEY في Streamlit ← إعدادات التطبيق ← Secrets."
        ))
        return None

    schema = {
        "type": "object",
        "properties": {
            "questions": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "question": {"type": "string"},
                        "type": {"type": "string", "enum": ["mcq", "tf"]},
                        "options": {
                            "type": "array",
                            "items": {"type": "string"}
                        },
                        "answer": {"type": "string"},
                        "explanation": {"type": "string"},
                    },
                    "required": [
                        "question", "type", "options", "answer", "explanation"
                    ],
                    "additionalProperties": False,
                },
            }
        },
        "required": ["questions"],
        "additionalProperties": False,
    }

    prompt = f"""
Create exactly {count} useful study quiz questions based only on the source material.
Question format: {kind}. Difficulty: {difficulty}. Language: {language}.
For each multiple-choice question, provide exactly four options.
The answer must exactly match one of the options.
For true/false questions, provide exactly two options:
True and False (or صح and خطأ if the language is Arabic).
Include a short explanation for every answer.
Avoid duplicate questions. Do not invent facts outside the source material.
Return only data matching the required JSON schema.

SOURCE MATERIAL:
{material}
"""

    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_json_schema=schema,
                max_output_tokens=6000,
            ),
        )

        response_text = response.text
        if not response_text:
            st.error(t(
                "The AI returned an empty response. Please try again.",
                "لم يُرجع الذكاء الاصطناعي محتوى. حاول مرة أخرى."
            ))
            return None

        result = json.loads(response_text)
        valid = []

        for item in result.get("questions", []):
            if item.get("type") not in ("mcq", "tf"):
                continue

            options = item.get("options", [])
            if item.get("answer") not in options:
                continue
            if item["type"] == "mcq" and len(options) != 4:
                continue
            if item["type"] == "tf" and len(options) != 2:
                continue

            valid.append(item)

        if not valid:
            st.error(t(
                "No valid questions were generated. Please try again.",
                "لم يتم إنشاء أسئلة صالحة. حاول مرة أخرى."
            ))
            return None

        return valid

    except Exception as exc:
        st.error(t(
            f"Gemini generation failed: {exc}",
            f"فشل إنشاء الأسئلة عبر Gemini: {exc}"
        ))
        return None


# ---------- Scoring ----------
def calculate_score():
    correct = sum(
        1 for i, question in enumerate(st.session_state.questions)
        if st.session_state.answers.get(str(i)) == question["answer"]
    )
    total = len(st.session_state.questions)
    percent = round(correct * 100 / total) if total else 0
    st.session_state.submitted = True
    st.session_state.history.insert(0, {
        "Date": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "Source": st.session_state.source_name or "Study material",
        "Correct": correct,
        "Total": total,
        "Score": f"{percent}%"
    })


# ---------- Home ----------
page = st.session_state.page

if page == "Home":
    st.markdown(
        f"<div class='hero'><h1>{t('Welcome to','مرحباً بك في')} "
        "<span>Examify AI</span> 🎓</h1>"
        f"<h3>{t('Your Smart AI-Powered Quiz Generator','منشئ الاختبارات الذكي بالذكاء الاصطناعي')}</h3>"
        f"<p>{t('Upload a PDF or paste your notes, generate a quiz, answer questions, and review your score.', 'ارفع ملف PDF أو الصق ملاحظاتك، وأنشئ اختباراً تفاعلياً ثم راجع نتيجتك.')}</p></div>",
        unsafe_allow_html=True,
    )
    a, b, c = st.columns(3)
    a.metric(t("Completed quizzes", "الاختبارات المكتملة"), len(st.session_state.history))
    scores = [int(x["Score"].replace("%", "")) for x in st.session_state.history]
    b.metric(
        t("Average score", "متوسط الدرجات"),
        f"{round(sum(scores)/len(scores))}%" if scores else "—"
    )
    c.metric(t("Best score", "أفضل نتيجة"), f"{max(scores)}%" if scores else "—")

    if st.button(t("✨ Create a new quiz →", "✨ إنشاء اختبار جديد ←")):
        st.session_state.page = "Create Quiz"
        st.rerun()

    st.subheader(t("How it works", "كيف يعمل التطبيق"))
    st.write(t(
        "1. Upload a PDF or enter text.  2. Choose quiz settings.  3. Generate and answer.  4. Review your score and explanations.",
        "١. ارفع PDF أو أدخل نصاً. ٢. اختر الإعدادات. ٣. أنشئ الاختبار وأجب. ٤. راجع النتيجة والتفسيرات."
    ))


# ---------- Create quiz ----------
elif page == "Create Quiz":
    st.title(t("📚 Create your quiz", "📚 أنشئ اختبارك"))
    pdf_tab, text_tab = st.tabs([t("Upload PDF", "رفع PDF"), t("Enter Text", "إدخال نص")])

    with pdf_tab:
        uploaded = st.file_uploader(
            t("Choose a PDF file", "اختر ملف PDF"),
            type=["pdf"]
        )
        if uploaded and st.button(t("Extract PDF text", "استخراج النص من PDF")):
            try:
                st.session_state.study_text = extract_pdf(uploaded)
                st.session_state.source_name = uploaded.name
                st.success(t(
                    "PDF text extracted successfully.",
                    "تم استخراج نص PDF بنجاح."
                ))
            except Exception as exc:
                st.error(str(exc))

    with text_tab:
        typed_text = st.text_area(
            t("Paste your study material", "الصق المادة الدراسية هنا"),
            height=220,
            placeholder=t("Paste lecture notes here...", "الصق ملاحظات المحاضرة هنا...")
        )
        if st.button(t("Use this text", "استخدام هذا النص")):
            if len(typed_text.strip()) < 80:
                st.warning(t(
                    "Please enter at least 80 characters.",
                    "أدخل 80 حرفاً على الأقل."
                ))
            else:
                st.session_state.study_text = typed_text.strip()[:24000]
                st.session_state.source_name = t("Pasted text", "نص مُدخل")
                st.success(t("Study material is ready.", "المادة الدراسية جاهزة."))

    if st.session_state.study_text:
        st.info(t(
            f"Ready source: {st.session_state.source_name} • {len(st.session_state.study_text):,} characters",
            f"المصدر جاهز: {st.session_state.source_name} • {len(st.session_state.study_text):,} حرف"
        ))
        with st.expander(t("Preview study material", "معاينة المادة الدراسية")):
            st.text(st.session_state.study_text[:2500])

        if st.button(t("Generate quiz with AI 🚀", "أنشئ الاختبار بالذكاء الاصطناعي 🚀"), type="primary"):
            with st.spinner(t("Generating questions...", "جارٍ إنشاء الأسئلة...")):
                new_questions = generate_questions(
                    st.session_state.study_text,
                    st.session_state.question_count,
                    st.session_state.question_type,
                    st.session_state.difficulty,
                    st.session_state.question_language,
                )

            if new_questions:
                st.session_state.questions = new_questions
                st.session_state.answers = {}
                st.session_state.submitted = False
                st.session_state.page = "Take Quiz"
                st.rerun()


# ---------- Settings ----------
elif page == "Quiz Settings":
    st.title(t("⚙️ Quiz Settings", "⚙️ إعدادات الاختبار"))
    st.session_state.question_count = st.number_input(
        t("Number of questions", "عدد الأسئلة"),
        min_value=1,
        max_value=20,
        value=int(st.session_state.question_count),
    )
    st.session_state.question_type = st.selectbox(
        t("Question type", "نوع الأسئلة"),
        ["Mixed", "Multiple Choice", "True / False"],
        index=["Mixed", "Multiple Choice", "True / False"].index(
            st.session_state.question_type
        ),
    )
    st.session_state.difficulty = st.selectbox(
        t("Difficulty", "مستوى الصعوبة"),
        ["Easy", "Medium", "Hard"],
        index=["Easy", "Medium", "Hard"].index(st.session_state.difficulty),
    )
    st.session_state.question_language = st.selectbox(
        t("Question language", "لغة الأسئلة"),
        ["Same as content", "English", "Arabic"],
        index=["Same as content", "English", "Arabic"].index(
            st.session_state.question_language
        ),
    )
    st.success(t(
        "Settings are saved for your next quiz.",
        "تم حفظ الإعدادات للاختبار القادم."
    ))


# ---------- Take quiz ----------
elif page == "Take Quiz":
    st.title(t("📝 Take your quiz", "📝 حل الاختبار"))

    if not st.session_state.questions:
        st.info(t(
            "There is no active quiz. Create one first.",
            "لا يوجد اختبار حالي. أنشئ اختباراً أولاً."
        ))
        if st.button(t("Create a quiz", "إنشاء اختبار")):
            st.session_state.page = "Create Quiz"
            st.rerun()

    elif not st.session_state.submitted:
        with st.form("examify_answers"):
            chosen_answers = {}
            for i, question in enumerate(st.session_state.questions):
                st.markdown(f"**{i + 1}. {question['question']}**")
                chosen_answers[str(i)] = st.radio(
                    t("Choose one answer", "اختر إجابة واحدة"),
                    question["options"],
                    index=None,
                    key=f"examify_answer_{i}",
                    label_visibility="collapsed",
                )
                st.divider()

            submit = st.form_submit_button(
                t("Submit answers", "تسليم الإجابات"),
                type="primary"
            )

        if submit:
            missing = [k for k, v in chosen_answers.items() if v is None]
            if missing:
                st.warning(t(
                    f"Please answer all questions. Unanswered: {len(missing)}",
                    f"أجب عن جميع الأسئلة. الأسئلة غير المجابة: {len(missing)}"
                ))
            else:
                st.session_state.answers = chosen_answers
                calculate_score()
                st.rerun()

    else:
        correct = sum(
            1 for i, question in enumerate(st.session_state.questions)
            if st.session_state.answers.get(str(i)) == question["answer"]
        )
        total = len(st.session_state.questions)
        score = round(correct * 100 / total)
        st.success(t(
            f"Your score: {correct}/{total} ({score}%)",
            f"نتيجتك: {correct}/{total} ({score}%)"
        ))
        st.progress(score / 100)

        for i, question in enumerate(st.session_state.questions):
            user_answer = st.session_state.answers.get(str(i))
            is_correct = user_answer == question["answer"]
            st.markdown(f"**{i + 1}. {question['question']}**")
            st.write(
                ("✅ " if is_correct else "❌ ")
                + t("Your answer: ", "إجابتك: ")
                + str(user_answer)
            )
            if not is_correct:
                st.write(
                    t("Correct answer: ", "الإجابة الصحيحة: ")
                    + question["answer"]
                )
            st.caption(
                t("Explanation: ", "التفسير: ") + question["explanation"]
            )
            st.divider()

        if st.button(t("Create another quiz", "إنشاء اختبار آخر")):
            st.session_state.questions = []
            st.session_state.answers = {}
            st.session_state.submitted = False
            st.session_state.page = "Create Quiz"
            st.rerun()


# ---------- Results ----------
elif page == "Results":
    st.title(t("📊 Results", "📊 النتائج"))
    if st.session_state.history:
        latest = st.session_state.history[0]
        x, y, z = st.columns(3)
        x.metric(t("Latest score", "آخر نتيجة"), latest["Score"])
        y.metric(
            t("Correct answers", "الإجابات الصحيحة"),
            f'{latest["Correct"]}/{latest["Total"]}'
        )
        z.metric(
            t("Quizzes completed", "الاختبارات المكتملة"),
            len(st.session_state.history)
        )
        st.write(t("Source: ", "المصدر: ") + latest["Source"])
    else:
        st.info(t(
            "Complete a quiz to see your results.",
            "أكمل اختباراً لعرض نتائجك."
        ))


# ---------- History ----------
elif page == "History":
    st.title(t("📜 Quiz history", "📜 سجل الاختبارات"))
    if st.session_state.history:
        st.dataframe(
            st.session_state.history,
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info(t(
            "No completed quizzes in this session yet.",
            "لا توجد اختبارات مكتملة في هذه الجلسة بعد."
        ))

st.markdown(
    "<br><div style='text-align:center;color:#9293b0;font-size:12px'>"
    "Examify AI • Turn Learning into Testing.</div>",
    unsafe_allow_html=True
)
