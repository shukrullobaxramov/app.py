import io
import os

import google.generativeai as genai
import pandas as pd
import streamlit as st
from docx import Document
from docx.shared import Pt
from PIL import Image
from PyPDF2 import PdfReader
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer
from xml.sax.saxutils import escape

# ============ SOZLAMALAR (shu yerni o'zgartiring) ============
APP_NAME = "Ijtimoiy himoya ijro"
LOGO_PATH = "logo.png"          # Ijtimoiy himoya logosi (app.py bilan bir papkaga qo'ying)
PRIMARY = "#1F4E9C"             # Asosiy rang (logo rangiga moslab o'zgartiring)
PRIMARY_DARK = "#143A75"
ACCENT = "#E8F0FB"

# Inson markazining 5 ta shubasi (nomlarini shu yerga yozing)
SHUBALAR = [
    "1. 1-shuba nomi",
    "2. 2-shuba nomi",
    "3. 3-shuba nomi",
    "4. 4-shuba nomi",
    "5. 5-shuba nomi",
]
# ==============================================================

st.set_page_config(
    page_title=f"{APP_NAME} | Zangiota",
    page_icon=LOGO_PATH if os.path.exists(LOGO_PATH) else "🏛",
    layout="wide",
)

# Dizayn (logo ranglariga mos)
st.markdown(
    f"""
    <style>
    h1, h2, h3 {{ color: {PRIMARY_DARK}; }}
    .stButton > button, .stDownloadButton > button {{
        background-color: {PRIMARY}; color: white; border: none;
        border-radius: 8px; padding: 0.5rem 1.2rem;
    }}
    .stButton > button:hover, .stDownloadButton > button:hover {{
        background-color: {PRIMARY_DARK}; color: white;
    }}
    [data-testid="stSidebar"] {{ background-color: {ACCENT}; }}
    .brand {{ text-align: center; color: {PRIMARY_DARK}; }}
    </style>
    """,
    unsafe_allow_html=True,
)


def show_logo(width):
    if os.path.exists(LOGO_PATH):
        st.image(LOGO_PATH, width=width)


# --- LOGIN TIZIMI ---
def check_password():
    if "password_correct" not in st.session_state:
        st.session_state["password_correct"] = False

    if st.session_state["password_correct"]:
        return True

    _, mid, _ = st.columns([1, 1, 1])
    with mid:
        show_logo(140)
    st.markdown(f"<h1 class='brand'>{APP_NAME} tizimi</h1>", unsafe_allow_html=True)
    st.markdown(
        "<p style='text-align: center;'>Tizimga kirish uchun login va parolni kiriting</p>",
        unsafe_allow_html=True,
    )

    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        username = st.text_input("Login")
        password = st.text_input("Parol", type="password")
        if st.button("Kirish"):
            creds = st.secrets.get("credentials", {})
            if username in creds and str(creds[username]) == password:
                st.session_state["password_correct"] = True
                st.rerun()
            else:
                st.error("❌ Login yoki parol noto'g'ri!")
    return False


if not check_password():
    st.stop()

# --- API SOZLAMASI ---
if "GEMINI_API_KEY" in st.secrets:
    try:
        genai.configure(api_key=st.secrets["GEMINI_API_KEY"])

        available_models = [
            m.name
            for m in genai.list_models()
            if "generateContent" in getattr(m, "supported_generation_methods", [])
            and not any(bad in m.name.lower() for bad in ["tts", "audio", "imagen", "veo", "embedding"])
        ]

        target_models = [
            "models/gemini-2.5-flash",
            "models/gemini-2.5-pro",
            "models/gemini-2.0-flash",
            "models/gemini-1.5-flash",
            "models/gemini-1.5-pro",
        ]

        selected_model_name = next((t for t in target_models if t in available_models), None)
        if not selected_model_name:
            selected_model_name = available_models[0] if available_models else "models/gemini-2.5-flash"

        model = genai.GenerativeModel(selected_model_name)
    except Exception as e:
        st.error(f"API ulanishda xato: {e}")
        st.stop()
else:
    st.error("Secrets bo'limida API kalit topilmadi!")
    st.stop()


# --- YORDAMCHI FUNKSIYALAR ---
def extract_file_content(uploaded_file, label):
    if uploaded_file is None:
        return []
    raw_bytes = uploaded_file.getvalue()
    if uploaded_file.type == "application/pdf":
        reader = PdfReader(io.BytesIO(raw_bytes))
        text = "\n".join([(p.extract_text() or "") for p in reader.pages]).strip()
        return [f"{label} (PDF matn): {text}"] if text else []
    img = Image.open(io.BytesIO(raw_bytes))
    return [f"{label} (rasm):", img]


def make_docx(text, title):
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(14)
    for line in text.split("\n"):
        doc.add_paragraph(line.replace("**", "").replace("#", "").strip())
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _register_pdf_font():
    candidates = [
        "DejaVuSans.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "C:/Windows/Fonts/times.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                pdfmetrics.registerFont(TTFont("DocFont", path))
                return "DocFont"
            except Exception:
                continue
    return "Helvetica"


def make_pdf(text):
    font = _register_pdf_font()
    buf = io.BytesIO()
    pdf = SimpleDocTemplate(
        buf, pagesize=A4, leftMargin=60, rightMargin=40, topMargin=50, bottomMargin=50
    )
    style = ParagraphStyle("body", fontName=font, fontSize=12, leading=17)
    story = []
    for line in text.split("\n"):
        clean = line.replace("**", "").replace("#", "").strip()
        story.append(Paragraph(escape(clean) if clean else "&nbsp;", style))
        story.append(Spacer(1, 3))
    pdf.build(story)
    return buf.getvalue()


# --- SIDEBAR ---
with st.sidebar:
    show_logo(110)
    st.markdown(f"### {APP_NAME}")
    st.markdown("### 📋 MENYU")
    menu = st.radio("", ["Javob xati yozish", "Muammolar tahlili"], label_visibility="collapsed")
    st.markdown("---")
    if st.button("Chiqish"):
        st.session_state["password_correct"] = False
        st.rerun()

# --- JAVOB XATI YOZISH ---
if menu == "Javob xati yozish":
    head1, head2 = st.columns([1, 6])
    with head1:
        show_logo(90)
    with head2:
        st.title(f"{APP_NAME.upper()} | Zangiota")
        st.subheader("Asosiy oyna")

    hujjat_turi = st.radio(
        "📄 Hujjat turi:",
        ["Javob xati", "Ma'lumotnoma", "Yig'ilish bayoni", "Dalolatnoma"],
        horizontal=True,
    )
    murojaat = st.file_uploader("📥 Asosiy faylni yuklang (PDF yoki Rasm):", type=["png", "jpg", "jpeg", "pdf"])

    if murojaat:
        st.markdown("---")
        col1, col2 = st.columns(2)
        with col1:
            shuba = st.selectbox("🏢 Shubani tanlang:", SHUBALAR)
            ilova = st.file_uploader("📎 Ilova (ixtiyoriy):", type=["png", "jpg", "jpeg", "pdf"])
        with col2:
            izoh = st.text_area(
                "✍️ Qo'shimcha ko'rsatma:",
                placeholder="Masalan: Arizani qanoatlantirish haqida...",
                height=120,
            )

        if st.button("🚀 HUJJATNI TAYYORLASH"):
            with st.spinner("⏳ AI tahlil qilmoqda..."):
                try:
                    prompt = (
                        f"Siz 'Inson' ijtimoiy xizmatlar markazining «{shuba}» shubasi nomidan ish yuritasiz. "
                        f"'{hujjat_turi}' tayyorlang. "
                        "Faqat lotin alifbosida, rasmiy uslubda bo'lsin. "
                        "Oʻ va gʻ harflari uchun oddiy apostrof (o', g') ishlating. "
                        "Mahalla nomini o'zingizdan qo'shmang."
                    )
                    content = [prompt]
                    content.extend(extract_file_content(murojaat, "Asosiy hujjat"))
                    content.extend(extract_file_content(ilova, "Ilova"))
                    if izoh:
                        content.append(f"Ko'rsatma: {izoh}")

                    res = model.generate_content(content)
                    # Yuklab olish tugmalari sahifa qayta yuklanganda yo'qolmasligi uchun saqlaymiz
                    st.session_state["natija"] = {"text": res.text, "tur": hujjat_turi}
                except Exception as e:
                    st.error(f"Xatolik: {e}")

    natija = st.session_state.get("natija")
    if natija:
        text, tur = natija["text"], natija["tur"]
        st.success("✅ Loyiha tayyorlandi!")
        st.markdown("### 📄 Hujjat matni:")
        st.info(text)

        st.markdown("### 📥 Yuklab olish")
        d1, d2, d3 = st.columns(3)
        with d1:
            st.download_button("📝 Word (.docx)", make_docx(text, tur), file_name=f"{tur}.docx",
                               mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document")
        with d2:
            st.download_button("📕 PDF (.pdf)", make_pdf(text), file_name=f"{tur}.pdf", mime="application/pdf")
        with d3:
            st.download_button("📄 Matn (.txt)", text, file_name=f"{tur}.txt")

# --- MUAMMOLAR TAHLILI ---
elif menu == "Muammolar tahlili":
    st.title("📊 Yo'nalishlar bo'yicha tahlil")
    st.write("Murojaatlardagi asosiy muammolar statistikasi")

    stats_data = {
        "Muammo yo'nalishi": [
            "Tabiiy gaz", "Elektr energiyasi", "Ichimlik suvi",
            "Yo'l va infratuzilma", "Moddiy yordam", "Bandlik", "Boshqa",
        ],
        "Soni": [45, 38, 22, 56, 89, 41, 15],
    }
    df = pd.DataFrame(stats_data)
    st.table(df)
    st.bar_chart(df.set_index("Muammo yo'nalishi"))
