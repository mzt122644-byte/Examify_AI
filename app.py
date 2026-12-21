import json
from datetime import datetime
from io import BytesIO

import streamlit as st

from google import genai
from google.genai import types
from pypdf import PdfReader
from supabase import create_client
from streamlit_cookies_manager import EncryptedCookieManager
st.set_page_config(page_title="Examify AI", page_icon="🎓", layout="wide")
cookies = EncryptedCookieManager(
    prefix="examify-ai/",
    password=st.secrets["COOKIES_PASSWORD"]
)

if not cookies.ready():
    st.stop()
supabase = create_client(
    st.secrets["SUPABASE_URL"],
    st.secrets["SUPABASE_KEY"]
)


saved_access_token = cookies.get("access_token")
saved_refresh_token = cookies.get("refresh_token")

if saved_access_token and saved_refresh_token:
    st.session_state.access_token = saved_access_token
    st.session_state.refresh_token = saved_refresh_token
# ---------- Supabase Authentication ----------
if "user" not in st.session_state:
    st.session_state.user = None
# ---------- Session state ----------
DEFAULTS = {
        "profile_name": "",
    "profile_email": "",
    "profile_bio": "",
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

if (
    st.session_state.get("access_token")
    and st.session_state.get("refresh_token")
):
    try:
        session_result = supabase.auth.set_session(
            st.session_state.access_token,
            st.session_state.refresh_token
        )
        st.session_state.user = session_result.user

    except Exception:
        st.session_state.user = None
        st.session_state.access_token = None
        st.session_state.refresh_token = None
AR = st.session_state.language == "العربية"


def t(en, ar):
    return ar if AR else en


# ---------- Appearance ----------
st.markdown("""

<style>
@import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800&family=Inter:wght@400;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: Inter, Cairo, sans-serif;
}

/* Main application */
.stApp,
[data-testid="stAppViewContainer"] {
    background: var(--background-color);
    color: var(--text-color);
}

/* Main text */
.stApp p,
.stApp label,
.stApp h1,
.stApp h2,
.stApp h3,
.stApp h4,
.stApp li,
.stApp span {
    color: var(--text-color);
}

/* Cards */
.hero, .card {
    background: var(--secondary-background-color);
    color: var(--text-color);
    border: 1px solid var(--primary-color);
    border-radius: 20px;
    padding: 22px;
    margin-bottom: 16px;
}

.hero h1, .card h3 {
    color: var(--text-color);
    font-weight: 800;
}

.card p {
    color: var(--text-color);
    opacity: 0.8;
}

/* Solid Sidebar Background */
section[data-testid="stSidebar"] {
    background: #101044 !important;
    opacity: 1 !important;
}

section[data-testid="stSidebar"] > div,
section[data-testid="stSidebar"] [data-testid="stSidebarContent"],
section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {
    background: #101044 !important;
    opacity: 1 !important;
}

section[data-testid="stSidebar"] * {
    color: #FFFFFF !important;
}


/* Input fields */
.stTextInput input,
.stTextArea textarea,
.stNumberInput input {
    background: var(--secondary-background-color);
    color: var(--text-color);
    border: 1px solid var(--primary-color);
}

/* Select boxes */
[data-baseweb="select"] > div {
    background: var(--secondary-background-color);
    color: var(--text-color);
}

/* Buttons */
div.stButton > button {
    background: var(--primary-color);
    color: white;
    border: none;
    border-radius: 13px;
    font-weight: 700;
    min-height: 42px;
}

div.stButton > button:hover {
    filter: brightness(1.1);
    color: white;
}

/* Section titles */
.section-title {
    color: var(--text-color);
    font-weight: 800;
    margin-top: 24px;
}
</style>""", unsafe_allow_html=True)

# ---------- Navigation ----------
PAGES = [
    "Home",
    "Create Quiz",
    "Quiz Settings",
    "Take Quiz",
    "Results",
    "Profile",
    "History",
]

AR_PAGES = [
    "الرئيسية",
    "إنشاء اختبار",
    "إعدادات الاختبار",
    "حل الاختبار",
    "النتائج",
    "الملف الشخصي",
    "السجل",
]

with st.sidebar:
    st.markdown(
        """
        <div style='text-align:center;padding:18px 0'>
            <div style='font-size:48px'>📘✨</div>
            <div style='font-size:27px;font-weight:800'>
                Examify <span style='color:#b18aff'>AI</span>
            </div>
            <i>Turn Learning into Testing.</i>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if st.session_state.user is None:
        st.subheader(t("Account", "الحساب"))

        auth_tab, signup_tab = st.tabs([
            t("Login", "دخول"),
            t("Sign Up", "إنشاء حساب")
        ])

        with auth_tab:
            email = st.text_input(t("Email", "البريد الإلكتروني"))
            password = st.text_input(
                t("Password", "كلمة المرور"),
                type="password",
                key="login_password"
            )

            if st.button(t("Login", "دخول")):
                try:
                    result = supabase.auth.sign_in_with_password({
                        "email": email,
                        "password": password
                    })
                    st.session_state.user = result.user
                    st.session_state.access_token = result.session.access_token
                    st.session_state.refresh_token = result.session.refresh_token
                    cookies["access_token"] = result.session.access_token
                    cookies["refresh_token"] = result.session.refresh_token
                    cookies.save()
                    st.rerun()
                except Exception as e:
                    st.error(str(e))

        with signup_tab:
            new_email = st.text_input(
                t("Email", "البريد الإلكتروني"),
                key="signup_email"
            )
            new_password = st.text_input(
                t("Password", "كلمة المرور"),
                type="password",
                key="signup_password"
            )

            if st.button(t("Create Account", "إنشاء حساب")):
                try:
                    result = supabase.auth.sign_up({
                        "email": new_email,
                        "password": new_password
                    })
                    if result.session:
                        st.session_state.user = result.user
                        st.session_state.access_token = result.session.access_token
                        st.session_state.refresh_token = result.session.refresh_token
                        cookies["access_token"] = result.session.access_token
                        cookies["refresh_token"] = result.session.refresh_token
                        cookies.save()
                        st.rerun()
                    else:
                        st.info(t(
                            "Check your email to confirm your account.",
                            "تحقق من بريدك الإلكتروني لتأكيد الحساب."
                        ))
                except Exception as e:
                    st.error(str(e))


    else:
        st.success(t("You are logged in!", "تم تسجيل دخولك!"))

        if st.button(t("Logout", "تسجيل الخروج")):
            supabase.auth.sign_out()
            st.session_state.user = None
            st.session_state.access_token = None
            st.session_state.refresh_token = None
            cookies["access_token"] = ""
            cookies["refresh_token"] = ""
            cookies.save()
            st.session_state.profile_loaded_for = None
            st.rerun()

    current_pages = AR_PAGES if AR else PAGES
    current_page = (
        AR_PAGES[PAGES.index(st.session_state.page)]
        if AR else st.session_state.page
    )

    chosen = st.radio(
        t("Navigation", "التنقل"),
        current_pages,
        index=current_pages.index(current_page),
    )

    st.session_state.page = PAGES[
        (AR_PAGES if AR else PAGES).index(chosen)
    ]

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


# ---------- Navigation helper ----------
def go_to(page):
    st.session_state.page = page
    st.rerun()


# ---------- PDF extraction ----------
def extract_pdf(uploaded_file):
    reader = PdfReader(BytesIO(uploaded_file.getvalue()))

    text = "\n".join(
        (page.extract_text() or "")
        for page in reader.pages
    ).strip()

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
                        "type": {
                            "type": "string",
                            "enum": ["mcq", "tf"]
                        },
                        "options": {
                            "type": "array",
                            "items": {"type": "string"}
                        },
                        "answer": {"type": "string"},
                        "explanation": {"type": "string"},
                    },
                    "required": [
                        "question",
                        "type",
                        "options",
                        "answer",
                        "explanation"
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

Question format: {kind}.
Difficulty: {difficulty}.
Language: {language}.

For each multiple-choice question, provide exactly four options.
The answer must exactly match one of the options.

For true/false questions, provide exactly two options:
True and False (or صح and خطأ if the language is Arabic).

Include a short explanation for every answer.
Avoid duplicate questions.
Do not invent facts outside the source material.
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
        1
        for i, question in enumerate(st.session_state.questions)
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


# ---------- Current page ----------
page = st.session_state.page


# ==================================================
# HOME - NEW DASHBOARD
# ==================================================
if page == "Home":

    st.markdown(
        f"""
        <div class='hero'>
            <h1>
                {t('Welcome to', 'مرحباً بك في')}
                <span>Examify AI</span> 🎓
            </h1>
            <h3>
                {t(
                    'Your Smart AI-Powered Learning Assistant',
                    'مساعدك الذكي للتعلم بالذكاء الاصطناعي'
                )}
            </h3>
            <p>
                {t(
                    'Turn your study materials into interactive quizzes. Learn, practice, and track your progress.',
                    'حوّل موادك الدراسية إلى اختبارات تفاعلية. تعلّم وتدرّب وتابع تقدمك.'
                )}
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Statistics
    scores = [
        int(x["Score"].replace("%", ""))
        for x in st.session_state.history
    ]

    average = (
        round(sum(scores) / len(scores))
        if scores else 0
    )

    best = max(scores) if scores else 0

    st.markdown(
        f"<h3 class='section-title'>{t('Your Overview', 'نظرة عامة')}</h3>",
        unsafe_allow_html=True,
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        t("Completed Quizzes", "الاختبارات المكتملة"),
        len(st.session_state.history),
        "📚"
    )

    col2.metric(
        t("Average Score", "متوسط الدرجات"),
        f"{average}%" if scores else "—",
        "📊"
    )

    col3.metric(
        t("Best Score", "أفضل نتيجة"),
        f"{best}%" if scores else "—",
        "🏆"
    )
    # Performance Chart
    st.markdown(
        f"<h3 class='section-title'>{t('📈 Performance Progress', '📈 تطور الأداء')}</h3>",
        unsafe_allow_html=True,
    )

    if scores:
        chart_scores = list(reversed(scores))

        st.line_chart(
            {"Score (%)": chart_scores},
            y="Score (%)",
            use_container_width=True
        )
    else:
        st.info(t(
            "Complete a quiz to see your performance chart.",
            "أكمل اختباراً لرؤية الرسم البياني لأدائك."
        ))
    # Student Level
    st.markdown(
        f"<h3 class='section-title'>{t('🏆 Your Learning Level', '🏆 مستواك التعليمي')}</h3>",
        unsafe_allow_html=True,
    )

    if average >= 90:
        level = t("Expert 🏆", "محترف 🏆")
    elif average >= 75:
        level = t("Advanced 🚀", "متقدم 🚀")
    elif average >= 50:
        level = t("Intermediate ⭐", "متوسط ⭐")
    else:
        level = t("Beginner 🌱", "مبتدئ 🌱")

    st.subheader(level)
    st.progress(average / 100)

    st.caption(
        t(
            f"Your current progress: {average}%",
            f"تقدمك الحالي: {average}%"
        )
    )
    # Achievements & Badges
    st.markdown(
        f"<h3 class='section-title'>{t('🏆 Achievements & Badges', '🏆 الإنجازات والشارات')}</h3>",
        unsafe_allow_html=True,
    )

    quiz_total = len(st.session_state.history)

    badge1, badge2, badge3 = st.columns(3)

    with badge1:
        if quiz_total >= 1:
            st.success("🥉 First Quiz\n\n" + t("Unlocked", "تم فتحها"))
        else:
            st.info("🥉 First Quiz\n\n" + t("Locked", "مغلقة"))

    with badge2:
        if quiz_total >= 10:
            st.success("🥈 Quiz Master\n\n" + t("Unlocked", "تم فتحها"))
        else:
            st.info("🥈 Quiz Master\n\n" + t("Locked", "مغلقة"))

    with badge3:
        if best >= 90:
            st.success("🥇 Excellent Score\n\n" + t("Unlocked", "تم فتحها"))
        else:
            st.info("🥇 Excellent Score\n\n" + t("Locked", "مغلقة"))
    # Create quiz cards
    st.markdown(
        f"<h3 class='section-title'>{t('Create a New Quiz', 'أنشئ اختباراً جديداً')}</h3>",
        unsafe_allow_html=True,
    )

    left, right = st.columns(2)

    with left:
        st.markdown(
            f"""
            <div class='card'>
                <h3>📄 {t('Quiz from PDF', 'اختبار من ملف PDF')}</h3>
                <p>
                    {t(
                        'Upload your lecture or study PDF and let AI create questions.',
                        'ارفع ملف المحاضرة أو المادة الدراسية ودع الذكاء الاصطناعي ينشئ الأسئلة.'
                    )}
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if st.button(
            t("Upload PDF →", "رفع ملف PDF ←"),
            key="home_pdf",
            use_container_width=True
        ):
            go_to("Create Quiz")

    with right:
        st.markdown(
            f"""
            <div class='card'>
                <h3>✍️ {t('Quiz from Text', 'اختبار من نص مكتوب')}</h3>
                <p>
                    {t(
                        'Paste your notes or any study material to generate a quiz.',
                        'الصق ملاحظاتك أو أي مادة دراسية لإنشاء اختبار.'
                    )}
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if st.button(
            t("Enter Text →", "إدخال النص ←"),
            key="home_text",
            use_container_width=True
        ):
            go_to("Create Quiz")

    # Quick access
    st.markdown(
        f"<h3 class='section-title'>{t('Quick Access', 'الوصول السريع')}</h3>",
        unsafe_allow_html=True,
    )

    q1, q2, q3 = st.columns(3)

    with q1:
        if st.button(
            t("⚙️ Quiz Settings", "⚙️ إعدادات الاختبار"),
            use_container_width=True
        ):
            go_to("Quiz Settings")

    with q2:
        if st.button(
            t("📊 My Results", "📊 نتائجي"),
            use_container_width=True
        ):
            go_to("Results")

    with q3:
        if st.button(
            t("📜 Quiz History", "📜 سجل الاختبارات"),
            use_container_width=True
        ):
            go_to("History")

    # How it works
    st.markdown(
        f"<h3 class='section-title'>{t('How Examify AI Works', 'كيف يعمل Examify AI')}</h3>",
        unsafe_allow_html=True,
    )

    steps = st.columns(4)

    step_data = [
        ("1️⃣", "Add Material", "أضف المادة"),
        ("2️⃣", "Set Preferences", "حدد الإعدادات"),
        ("3️⃣", "Generate Quiz", "أنشئ الاختبار"),
        ("4️⃣", "Review Results", "راجع النتائج"),
    ]

    for col, data in zip(steps, step_data):
        icon, en, ar = data

        with col:
            st.markdown(
                f"""
                <div class='card' style='text-align:center;min-height:115px'>
                    <div style='font-size:30px'>{icon}</div>
                    <b style='color:#29215f'>
                        {t(en, ar)}
                    </b>
                </div>
                """,
                unsafe_allow_html=True,
            )

    # Recent activity
    st.markdown(
        f"<h3 class='section-title'>{t('Recent Activity', 'النشاط الأخير')}</h3>",
        unsafe_allow_html=True,
    )

    if st.session_state.history:

        st.dataframe(
            st.session_state.history[:5],
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info(t(
            "Your recent quizzes will appear here after you complete your first quiz.",
            "ستظهر اختباراتك الأخيرة هنا بعد إكمال أول اختبار."
        ))


# ==================================================
# CREATE QUIZ
# ==================================================
elif page == "Create Quiz":

    st.title(t("📚 Create your quiz", "📚 أنشئ اختبارك"))

    pdf_tab, text_tab = st.tabs([
        t("Upload PDF", "رفع PDF"),
        t("Enter Text", "إدخال نص")
    ])

    with pdf_tab:

        uploaded = st.file_uploader(
            t("Choose a PDF file", "اختر ملف PDF"),
            type=["pdf"]
        )

        if uploaded and st.button(
            t("Extract PDF text", "استخراج النص من PDF")
        ):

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
            placeholder=t(
                "Paste lecture notes here...",
                "الصق ملاحظات المحاضرة هنا..."
            )
        )

        if st.button(
            t("Use this text", "استخدام هذا النص")
        ):

            if len(typed_text.strip()) < 80:

                st.warning(t(
                    "Please enter at least 80 characters.",
                    "أدخل 80 حرفاً على الأقل."
                ))

            else:

                st.session_state.study_text = typed_text.strip()[:24000]
                st.session_state.source_name = t(
                    "Pasted text",
                    "نص مُدخل"
                )

                st.success(t(
                    "Study material is ready.",
                    "المادة الدراسية جاهزة."
                ))

    if st.session_state.study_text:

        st.info(t(
            f"Ready source: {st.session_state.source_name} • {len(st.session_state.study_text):,} characters",
            f"المصدر جاهز: {st.session_state.source_name} • {len(st.session_state.study_text):,} حرف"
        ))

        with st.expander(
            t("Preview study material", "معاينة المادة الدراسية")
        ):
            st.text(st.session_state.study_text[:2500])

        if st.button(
            t("Generate quiz with AI 🚀", "أنشئ الاختبار بالذكاء الاصطناعي 🚀"),
            type="primary"
        ):

            with st.spinner(
                t("Generating questions...", "جارٍ إنشاء الأسئلة...")
            ):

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


# ==================================================
# SETTINGS
# ==================================================
elif page == "Quiz Settings":

    st.title(t("⚙️ Quiz Settings", "⚙️ إعدادات الاختبار"))

    st.session_state.question_count = st.number_input(
        t("Number of questions", "عدد الأسئلة"),
        min_value=1,
        max_value=30,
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
        index=["Easy", "Medium", "Hard"].index(
            st.session_state.difficulty
        ),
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


# ==================================================
# TAKE QUIZ
# ==================================================
elif page == "Take Quiz":

    st.title(t("📝 Take your quiz", "📝 حل الاختبار"))

    if not st.session_state.questions:

        st.info(t(
            "There is no active quiz. Create one first.",
            "لا يوجد اختبار حالي. أنشئ اختباراً أولاً."
        ))

        if st.button(t("Create a quiz", "إنشاء اختبار")):
            go_to("Create Quiz")

    elif not st.session_state.submitted:

        with st.form("examify_answers"):

            chosen_answers = {}

            for i, question in enumerate(st.session_state.questions):

                st.markdown(
                    f"**{i + 1}. {question['question']}**"
                )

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

            missing = [
                k for k, v in chosen_answers.items()
                if v is None
            ]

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
            1
            for i, question in enumerate(st.session_state.questions)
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

            st.markdown(
                f"**{i + 1}. {question['question']}**"
            )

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
                t("Explanation: ", "التفسير: ")
                + question["explanation"]
            )

            st.divider()

        if st.button(
            t("Create another quiz", "إنشاء اختبار آخر")
        ):

            st.session_state.questions = []
            st.session_state.answers = {}
            st.session_state.submitted = False
            st.session_state.page = "Create Quiz"

            st.rerun()


# ==================================================
# RESULTS
# ==================================================
elif page == "Results":

    st.title(t("📊 Results", "📊 النتائج"))

    if st.session_state.history:

        latest = st.session_state.history[0]

        x, y, z = st.columns(3)

        x.metric(
            t("Latest score", "آخر نتيجة"),
            latest["Score"]
        )

        y.metric(
            t("Correct answers", "الإجابات الصحيحة"),
            f'{latest["Correct"]}/{latest["Total"]}'
        )

        z.metric(
            t("Quizzes completed", "الاختبارات المكتملة"),
            len(st.session_state.history)
        )

        st.write(
            t("Source: ", "المصدر: ")
            + latest["Source"]
        )

        scores = [
            int(x["Score"].replace("%", ""))
            for x in st.session_state.history
        ]

        st.subheader(t(
            "Performance Overview",
            "نظرة عامة على الأداء"
        ))

        st.bar_chart(scores)

    else:

        st.info(t(
            "Complete a quiz to see your results.",
            "أكمل اختباراً لعرض نتائجك."
        ))


# ==================================================
# HISTORY
# ==================================================
elif page == "History":

    st.title(t("📜 Quiz History", "📜 سجل الاختبارات"))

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


elif page == "Profile":
    user_id = str(st.session_state.user.id)

    if st.session_state.get("profile_loaded_for") != user_id:
        try:
            result = supabase.table("profiles").select("*").eq(
                "id", user_id
            ).execute()

            if result.data:
                st.session_state.profile_name = result.data[0]["name"] or ""
                st.session_state.profile_email = result.data[0]["email"] or ""
                st.session_state.profile_bio = result.data[0]["bio"] or ""

            st.session_state.profile_loaded_for = user_id

        except Exception as e:
            st.error(str(e))
    st.title(t("👤 User Profile", "👤 الملف الشخصي"))
    st.write(t("Manage your personal information.", "إدارة معلوماتك الشخصية."))

    st.text_input(
        t("Full Name", "الاسم الكامل"),
        key="profile_name"
    )

    st.text_input(
        t("Email Address", "البريد الإلكتروني"),
        key="profile_email"
    )

    st.text_area(
        t("About Me", "نبذة عني"),
        key="profile_bio"
    )

    st.subheader(t("📊 My Statistics", "📊 إحصائياتي"))

    scores = [
        int(x["Score"].replace("%", ""))
        for x in st.session_state.history
    ]

    average = round(sum(scores) / len(scores)) if scores else 0

    col1, col2 = st.columns(2)

    col1.metric(
        t("Completed Quizzes", "الاختبارات المكتملة"),
        len(scores)
    )

    col2.metric(
        t("Average Score", "متوسط الدرجات"),
        f"{average}%"
    )

    st.divider()

    if st.button(t("Save Profile", "حفظ الملف الشخصي"), type="primary"):
        try:
            supabase.table("profiles").upsert({
                "id": str(st.session_state.user.id),
                "name": st.session_state.profile_name,
                "email": st.session_state.profile_email,
                "bio": st.session_state.profile_bio,
            }).execute()

            st.success(t(
                "Profile saved successfully! ✅",
                "تم حفظ الملف الشخصي بنجاح! ✅"
            ))

        except Exception as e:
            st.error(str(e))
# ---------- Footer ----------
st.markdown(
    """
    <br>
    <div style='text-align:center;color:#9293b0;font-size:12px'>
        Examify AI • Turn Learning into Testing.
    </div>
    """,
    unsafe_allow_html=True
)
