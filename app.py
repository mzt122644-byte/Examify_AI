import streamlit as st
from datetime import datetime

st.set_page_config(
    page_title="Examify AI",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

# -------------------- Language --------------------
if "lang" not in st.session_state:
    st.session_state.lang = "EN"

LANG = st.session_state.lang
AR = LANG == "AR"

T = {
    "brand": "Examify AI",
    "tagline": "حوّل التعلّم إلى اختبار." if AR else "Turn Learning into Testing.",
    "home": "الرئيسية" if AR else "Home",
    "upload": "رفع ملف PDF" if AR else "Upload PDF",
    "text": "إدخال نص" if AR else "Enter Text",
    "settings": "إعدادات الاختبار" if AR else "Quiz Settings",
    "results": "النتائج" if AR else "Results",
    "history": "السجل" if AR else "History",
    "welcome": "مرحباً بك في Examify AI!" if AR else "Welcome to Examify AI!",
    "subtitle": "منشئ الاختبارات الذكي المدعوم بالذكاء الاصطناعي" if AR else "Your Smart AI-Powered Quiz Generator",
    "intro": "ارفع محاضراتك أو أدخل النص، ودع الذكاء الاصطناعي ينشئ اختبارات تفاعلية لك." if AR else "Upload your lectures or enter text, and let AI create interactive quizzes for you.",
    "create": "إنشاء اختبار جديد" if AR else "Create New Quiz",
    "total": "إجمالي الاختبارات" if AR else "Total Quizzes",
    "average": "متوسط الدرجات" if AR else "Average Score",
    "best": "أفضل نتيجة" if AR else "Best Score",
    "study": "وقت الدراسة" if AR else "Study Time",
    "recent": "آخر الأنشطة" if AR else "Recent Activity",
    "view": "عرض الكل" if AR else "View All",
    "keep": "واصل التعلّم!" if AR else "Keep Learning!",
    "success": "المعرفة مفتاح النجاح." if AR else "Knowledge is the key to success.",
    "language": "اللغة" if AR else "Language",
    "choose": "اختر القسم من القائمة الجانبية." if AR else "Choose a section from the sidebar.",
}

# -------------------- Styling --------------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800&family=Inter:wght@400;500;600;700;800&display=swap');
:root { --navy:#101044; --purple:#6415e8; --blue:#2378f5; --ink:#15183f; }
html, body, [class*="css"] { font-family: 'Inter','Cairo',sans-serif; }
.stApp { background: linear-gradient(135deg,#f7f8ff 0%,#eef1ff 55%,#f8f4ff 100%); color:var(--ink); }
section[data-testid="stSidebar"] { background:linear-gradient(180deg,#101044 0%,#17175b 100%); }
section[data-testid="stSidebar"] * { color:#fff !important; }
.brand-box { padding: 8px 4px 24px 4px; text-align:center; }
.brand-icon { font-size:54px; line-height:1.2; }
.brand-name { font-size:28px; font-weight:800; letter-spacing:-1px; color:white; }
.brand-name span { color:#a56bff; }
.brand-tag { color:#d9d8ff; font-size:13px; font-style:italic; margin-top:4px; }
.hero { background:linear-gradient(110deg,#ffffff 0%,#f2efff 55%,#dfeeff 100%); border:1px solid #e6e2ff; border-radius:26px; padding:32px 34px; box-shadow:0 12px 34px rgba(60,48,150,.09); }
.hero h1 { font-size: clamp(28px,3.2vw,44px); color:#15143f; margin:0 0 8px 0; font-weight:800; }
.hero h1 span { color:#6515e8; }
.hero h3 { font-size:20px; margin:0 0 12px 0; color:#28245f; }
.hero p { color:#55577f; font-size:16px; margin-bottom:18px; }
.stat { border-radius:22px; padding:20px; min-height:126px; box-shadow:0 8px 22px rgba(40,50,120,.06); border:1px solid rgba(255,255,255,.8); }
.stat .label { color:#34365d; font-size:14px; font-weight:600; }
.stat .value { color:#11143c; font-size:32px; font-weight:800; margin-top:5px; }
.stat .emoji { font-size:26px; }
.activity { background:#fff; border:1px solid #e8e4ff; border-radius:22px; padding:20px 22px; box-shadow:0 8px 24px rgba(40,50,120,.06); }
.activity-row { display:flex; justify-content:space-between; gap:12px; padding:13px 0; border-bottom:1px solid #eeeefe; }
.activity-row:last-child { border-bottom:0; }
.pill { background:#dcfce9; color:#087a42; border-radius:20px; padding:5px 12px; font-weight:700; white-space:nowrap; }
.trophy { background:linear-gradient(135deg,#17105a,#6814d9); border-radius:22px; padding:26px; color:white; text-align:center; min-height:245px; display:flex; flex-direction:column; justify-content:center; }
.trophy .cup { font-size:62px; }
.trophy h2 { color:#ffd43b; margin:4px 0; }
.small-muted { color:#77799c; font-size:13px; }
div.stButton > button { border:0; border-radius:16px; background:linear-gradient(90deg,#6415e8,#3d43ed); color:white; font-weight:700; padding:0.65rem 1.2rem; }
div.stButton > button:hover { color:white; border:0; filter:brightness(1.08); }
h2, h3 { color:#171743; }
div[data-testid="stMetric"] { background:white; padding:14px; border-radius:16px; border:1px solid #eceaff; }
</style>
""", unsafe_allow_html=True)

# -------------------- Sidebar --------------------
with st.sidebar:
    st.markdown("""
    <div class="brand-box">
      <div class="brand-icon">📘✨</div>
      <div class="brand-name">Examify <span>AI</span></div>
      <div class="brand-tag">Turn Learning into Testing.</div>
    </div>
    """, unsafe_allow_html=True)
    pages = [T["home"], T["upload"], T["text"], T["settings"], T["results"], T["history"]]
    if "page" not in st.session_state:
        st.session_state.page = T["home"]
    selected = st.radio("Navigation", pages, index=pages.index(st.session_state.page) if st.session_state.page in pages else 0, label_visibility="collapsed")
    st.session_state.page = selected
    st.markdown("---")
    st.markdown(f"**{T['language']}**")
    lang_choice = st.radio("Language", ["English", "العربية"], index=0 if LANG == "EN" else 1, horizontal=True, label_visibility="collapsed")
    new_lang = "EN" if lang_choice == "English" else "AR"
    if new_lang != LANG:
        st.session_state.lang = new_lang
        st.session_state.page = "Home" if new_lang == "EN" else "الرئيسية"
        st.rerun()
    st.caption("Examify AI • Student Workspace")

# -------------------- Dashboard --------------------
if st.session_state.page == T["home"]:
    st.markdown(f"""
    <div class="hero">
      <h1>{T['welcome'].replace('Examify AI', '<span>Examify AI</span>')}</h1>
      <h3>{T['subtitle']} 🚀</h3>
      <p>{T['intro']}</p>
    </div>
    """, unsafe_allow_html=True)
    st.write("")
    if st.button("✨  " + T["create"] + "  →", use_container_width=False):
        st.session_state.page = T["upload"]
        st.rerun()
    st.write("")
    cols = st.columns(4)
    cards = [
        ("📝", "12", T["total"], "linear-gradient(135deg,#d8efff,#b9d8ff)"),
        ("✓", "85%", T["average"], "linear-gradient(135deg,#eee1ff,#d8c5ff)"),
        ("🏆", "98%", T["best"], "linear-gradient(135deg,#d7ffec,#b8f0dc)"),
        ("◷", "2h 30m", T["study"], "linear-gradient(135deg,#fff0cf,#ffe0b3)"),
    ]
    for col, (emoji, value, label, bg) in zip(cols, cards):
        with col:
            st.markdown(f'<div class="stat" style="background:{bg}"><div class="emoji">{emoji}</div><div class="value">{value}</div><div class="label">{label}</div></div>', unsafe_allow_html=True)
    st.write("")
    left, right = st.columns([1.45, 1])
    with left:
        st.markdown(f'<div class="activity"><h3>◷ &nbsp;{T["recent"]}</h3>', unsafe_allow_html=True)
        samples = [
            ("Computer Networks Quiz", "PDF • 10 Questions", "95%", "2h ago"),
            ("Programming Basics Quiz", "Text • 8 Questions", "75%", "1d ago"),
            ("Data Structures Quiz", "PDF • 12 Questions", "88%", "2d ago"),
        ]
        for title, detail, score, when in samples:
            st.markdown(f'<div class="activity-row"><div><b>{title}</b><br><span class="small-muted">{detail}</span></div><span class="pill">{score}</span><span class="small-muted">{when}</span></div>', unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)
    with right:
        st.markdown(f'<div class="trophy"><div class="cup">🏆</div><h2>{T["keep"]}</h2><div>{T["success"]}</div></div>', unsafe_allow_html=True)

# -------------------- Other pages: functional UI placeholders --------------------
elif st.session_state.page == T["upload"]:
    st.title("📄 " + T["upload"])
    st.write("Upload a lecture PDF to prepare it for quiz generation." if not AR else "ارفع ملف المحاضرة بصيغة PDF لتجهيزه لإنشاء الاختبار.")
    uploaded = st.file_uploader("Choose a PDF file" if not AR else "اختر ملف PDF", type=["pdf"])
    if uploaded:
        st.success(f"File selected: {uploaded.name}" if not AR else f"تم اختيار الملف: {uploaded.name}")
        st.info("PDF text extraction and AI question generation will be connected in the next development step." if not AR else "سنربط استخراج النصوص وتوليد الأسئلة بالذكاء الاصطناعي في الخطوة البرمجية التالية.")

elif st.session_state.page == T["text"]:
    st.title("✍️ " + T["text"])
    st.write("Paste your lecture notes below." if not AR else "الصق نص المحاضرة في المساحة أدناه.")
    st.text_area("Lecture content" if not AR else "محتوى المحاضرة", height=260, placeholder="Paste or type your study material here..." if not AR else "اكتب أو الصق محتوى المحاضرة هنا...")
    st.info("The AI generation engine will be connected in the next development step." if not AR else "سيتم ربط محرك توليد الأسئلة في الخطوة البرمجية التالية.")

elif st.session_state.page == T["settings"]:
    st.title("⚙️ " + T["settings"])
    c1, c2 = st.columns(2)
    with c1:
        st.number_input("Number of questions" if not AR else "عدد الأسئلة", min_value=1, max_value=50, value=10)
        st.selectbox("Question type" if not AR else "نوع الأسئلة", ["Multiple Choice", "True / False", "Mixed"] if not AR else ["اختيار من متعدد", "صح / خطأ", "مختلط"])
    with c2:
        st.selectbox("Difficulty" if not AR else "مستوى الصعوبة", ["Easy", "Medium", "Hard"] if not AR else ["سهل", "متوسط", "صعب"])
        st.selectbox("Language" if not AR else "لغة الأسئلة", ["English", "Arabic", "Same as content"] if not AR else ["الإنجليزية", "العربية", "حسب المحتوى"])
    st.info("Settings are ready for the quiz-generation workflow." if not AR else "الإعدادات جاهزة للربط بعملية إنشاء الاختبار.")

elif st.session_state.page == T["results"]:
    st.title("📊 " + T["results"])
    st.info("Your quiz analysis will appear here after you complete and submit a quiz." if not AR else "سيظهر تحليل أدائك هنا بعد إكمال الاختبار وتسليمه.")
    c1, c2, c3 = st.columns(3)
    c1.metric("Average score" if not AR else "متوسط الدرجات", "85%")
    c2.metric("Quizzes completed" if not AR else "اختبارات مكتملة", "12")
    c3.metric("Topics to review" if not AR else "موضوعات للمراجعة", "3")

elif st.session_state.page == T["history"]:
    st.title("📜 " + T["history"])
    st.write("Your previous quizzes will be listed here." if not AR else "ستظهر اختباراتك السابقة هنا.")
    st.dataframe(
        [
            {"Quiz": "Computer Networks", "Score": "95%", "Date": "2026-12-14"},
            {"Quiz": "Programming Basics", "Score": "75%", "Date": "2026-12-13"},
            {"Quiz": "Data Structures", "Score": "88%", "Date": "2026-12-12"},
        ],
        use_container_width=True,
        hide_index=True,
    )

st.markdown("<br><div style='text-align:center;color:#9293b0;font-size:12px'>Examify AI • Turn Learning into Testing.</div>", unsafe_allow_html=True)
