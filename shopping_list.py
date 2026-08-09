import streamlit as st
from openai import OpenAI
import json
import os
from datetime import datetime

st.set_page_config(
    page_title="רשימת קניות חכמה",
    page_icon="🛒",
    layout="centered"
)

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,700&family=Inter:wght@400;500;600&display=swap');

    :root {
        --bg: #FFFFFF;
        --surface: #F6F9F7;
        --surface-2: #E3EBE7;
        --accent-mint: #2FA873;
        --accent-orange: #E08A3C;
        --text: #1B2624;
        --text-muted: #6B7D77;
    }

    .stApp {
        direction: rtl;
        background: linear-gradient(180deg, #FCFEFD 0%, #F1F8F4 100%);
        position: relative;
    }
    .stApp::before {
        content: '';
        position: fixed;
        top: -120px; right: -120px;
        width: 340px; height: 340px;
        background: radial-gradient(circle, rgba(47,168,115,0.16), transparent 70%);
        filter: blur(8px);
        z-index: 0;
        pointer-events: none;
    }
    .stApp::after {
        content: '';
        position: fixed;
        bottom: -140px; left: -140px;
        width: 380px; height: 380px;
        background: radial-gradient(circle, rgba(224,138,60,0.14), transparent 70%);
        filter: blur(8px);
        z-index: 0;
        pointer-events: none;
    }
    [data-testid="stAppViewContainer"] { position: relative; z-index: 1; }

    html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

    .hero-title {
        font-family: 'Fraunces', serif;
        font-size: 2.3rem;
        font-weight: 700;
        color: var(--text);
        text-align: center;
        margin-bottom: 4px;
    }
    .hero-subtitle {
        text-align: center;
        color: var(--text-muted);
        font-size: 0.9rem;
        margin-bottom: 1.8rem;
    }

    .category-header {
        font-weight: 600;
        color: var(--accent-mint);
        font-size: 1.05rem;
        margin-bottom: 10px;
    }

    .qty-badge {
        background: var(--accent-orange);
        color: #ffffff;
        font-size: 0.7rem;
        font-weight: 600;
        padding: 2px 9px;
        border-radius: 999px;
        margin: 0 6px;
    }

    .note-badge {
        background: var(--surface-2);
        color: var(--text-muted);
        font-size: 0.7rem;
        padding: 2px 9px;
        border-radius: 999px;
        margin: 0 6px;
    }

    .stTextInput input, .stTextArea textarea {
        background-color: var(--surface) !important;
        color: var(--text) !important;
        border: 1px solid var(--surface-2) !important;
        border-radius: 10px !important;
    }

    .stButton button {
        background-color: transparent;
        color: var(--accent-mint);
        border: 1px solid var(--accent-mint);
        border-radius: 999px;
        padding: 6px 18px;
        font-weight: 500;
    }
    .stButton button:hover {
        background-color: var(--accent-mint);
        color: #ffffff;
    }

    [data-testid="stCheckbox"] label p {
        color: var(--text) !important;
    }

    div[data-testid="stVerticalBlockBorderWrapper"] {
        margin-bottom: 14px;
    }

    @media print {
        body * { visibility: hidden; }
        .print-area, .print-area * { visibility: visible; }
        .print-area {
            position: absolute;
            top: 0; left: 0; right: 0;
            margin: 0 auto;
        }
    }
</style>
""", unsafe_allow_html=True)

client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=st.secrets["הכנס את המפתח שלך כאן"],
)

IMAGES_FILE = "product_images.json"
IMAGES_DIR = "images"

CATEGORIES = ["ירקות ופירות", "מוצרי חלב", "מוצרי בשר", "מוצרי גבינה", "חטיפים", "אחר"]
CATEGORY_ICONS = {
    "ירקות ופירות": "🥦",
    "מוצרי חלב": "🥛",
    "מוצרי בשר": "🥩",
    "מוצרי גבינה": "🧀",
    "חטיפים": "🍪",
    "אחר": "📦",
}

SPECIAL_NOTES = {
    "ביצים": "חנות אחרת",
    "שמן זית": "חנות אחרת",
}


def load_product_images():
    if os.path.exists(IMAGES_FILE):
        try:
            with open(IMAGES_FILE, "r", encoding="utf-8") as f:
                content = f.read().strip()
                return json.loads(content) if content else {}
        except json.JSONDecodeError:
            return {}
    return {}


def save_product_images(product_images):
    with open(IMAGES_FILE, "w", encoding="utf-8") as f:
        json.dump(product_images, f, ensure_ascii=False, indent=2)


def normalize_name(name):
    return name.strip().lower()


def categorize_items(names):
    response = client.chat.completions.create(
        model="openai/gpt-4o-mini",
        messages=[
            {"role": "system", "content": (
                "אתה עוזר סיווג מוצרי מכולת. בהינתן רשימת שמות מוצרים, החזר אך ורק מערך JSON תקין "
                "(ללא טקסט נוסף, ללא markdown) של אובייקטים עם השדות name ו-category. "
                "category חייב להיות אחד מהערכים הבאים בדיוק: " + ", ".join(CATEGORIES) + ". "
                "אם מוצר לא מתאים באופן ברור לאחת הקטגוריות הספציפיות, סווג אותו כ'אחר'. "
                "לדוגמה: ביצים אינן מוצר חלב, סווגו אותן כ'אחר'. שמן זית ושמנים אחרים אינם ירקות או פירות, "
                "סווגו אותם כ'אחר' גם כן."
            )},
            {"role": "user", "content": json.dumps(names, ensure_ascii=False)}
        ]
    )
    raw = response.choices[0].message.content.strip().replace("```json", "").replace("```", "").strip()
    return json.loads(raw)


def build_print_html(items):
    date_str = datetime.now().strftime("%d/%m/%Y")
    html = (
        "<div style=\"background:#fff; color:#111; padding:28px; border-radius:12px; "
        "font-family: Georgia, 'Times New Roman', serif; max-width:480px; margin:20px auto; "
        "border:1px solid #ddd; direction:rtl;\">"
        "<h2 style=\"text-align:center; margin-bottom:2px;\">🛒 רשימת קניות</h2>"
        f"<p style=\"text-align:center; color:#777; font-size:0.85rem; margin-top:0;\">{date_str}</p>"
        "<hr style=\"border:none; border-top:1px solid #ddd;\">"
    )
    for category in CATEGORIES:
        cat_items = [i for i in items if i["category"] == category]
        if not cat_items:
            continue
        icon = CATEGORY_ICONS.get(category, "")
        html += f"<h4 style=\"margin:16px 0 6px 0;\">{icon} {category}</h4>"
        for item in cat_items:
            qty = f" ×{item['count']}" if item.get("count", 1) > 1 else ""
            note = f"  <span style=\"color:#999; font-size:0.8rem;\">(🏪 {SPECIAL_NOTES[normalize_name(item['name'])]})</span>" if normalize_name(item["name"]) in SPECIAL_NOTES else ""
            html += f"<p style=\"margin:3px 0; font-size:0.95rem;\">☐ {item['name']}{qty}{note}</p>"
    html += "</div>"
    return html


def build_print_text(items):
    date_str = datetime.now().strftime("%d/%m/%Y")
    lines = [f"רשימת קניות - {date_str}", ""]
    for category in CATEGORIES:
        cat_items = [i for i in items if i["category"] == category]
        if not cat_items:
            continue
        icon = CATEGORY_ICONS.get(category, "")
        lines.append(f"{icon} {category}")
        for item in cat_items:
            qty = f" x{item['count']}" if item.get("count", 1) > 1 else ""
            note = f" (חנות אחרת)" if normalize_name(item["name"]) in SPECIAL_NOTES else ""
            lines.append(f"[ ] {item['name']}{qty}{note}")
        lines.append("")
    return "\n".join(lines)


# הרשימה מתחילה ריקה בכל כניסה מחדש לאפליקציה - אין שמירה של הרשימה עצמה
if "shopping_items" not in st.session_state:
    st.session_state.shopping_items = []
if "show_print_view" not in st.session_state:
    st.session_state.show_print_view = False

product_images = load_product_images()

st.markdown("<div class='hero-title'>🛒 רשימת קניות חכמה</div>", unsafe_allow_html=True)
st.markdown("<div class='hero-subtitle'>מוסיפים פריט, וה-AI ממיין אותו לקטגוריה הנכונה</div>", unsafe_allow_html=True)

st.subheader("✏️ הוספת פריט")
col1, col2 = st.columns([4, 1])
with col1:
    manual_name = st.text_input("שם הפריט", key="manual_name", label_visibility="collapsed", placeholder="שם הפריט")
with col2:
    if st.button("➕ הוסף"):
        if manual_name:
            norm = normalize_name(manual_name)
            existing_idx = None
            for i, existing_item in enumerate(st.session_state.shopping_items):
                if normalize_name(existing_item["name"]) == norm:
                    existing_idx = i
                    break

            if existing_idx is not None:
                st.session_state.shopping_items[existing_idx]["count"] += 1
            else:
                with st.spinner("מסווגים..."):
                    try:
                        categorized = categorize_items([manual_name])
                        category = categorized[0].get("category", "אחר") if categorized else "אחר"
                    except Exception:
                        category = "אחר"
                st.session_state.shopping_items.append({
                    "name": manual_name,
                    "category": category,
                    "bought": False,
                    "count": 1
                })
            st.session_state.show_print_view = False
            st.rerun()

st.write("---")

if not st.session_state.shopping_items:
    st.info("הרשימה עדיין ריקה, הוסיפו פריטים למעלה.")
else:
    col_a, col_b, col_c = st.columns(3)
    with col_a:
        if st.button("🗑️ נקו שנקנו"):
            st.session_state.shopping_items = [i for i in st.session_state.shopping_items if not i["bought"]]
            st.rerun()
    with col_b:
        if st.button("🧹 נקו הכל"):
            st.session_state.shopping_items = []
            st.session_state.show_print_view = False
            st.rerun()
    with col_c:
        if st.button("🖨️ הכינו להדפסה"):
            st.session_state.show_print_view = True

    st.write("")

    for category in CATEGORIES:
        category_items = [item for item in st.session_state.shopping_items if item["category"] == category]
        if not category_items:
            continue

        with st.container(border=True):
            icon = CATEGORY_ICONS.get(category, "📦")
            st.markdown(f"<div class='category-header'>{icon} {category}</div>", unsafe_allow_html=True)

            for item in category_items:
                idx = st.session_state.shopping_items.index(item)
                norm_name = normalize_name(item["name"])
                key_base = f"{idx}_{norm_name}"
                img_path = product_images.get(norm_name)

                row_cols = st.columns([0.6, 3.4, 0.7, 0.7])

                with row_cols[0]:
                    checked = st.checkbox("", value=item["bought"], key=f"chk_{key_base}", label_visibility="collapsed")

                with row_cols[1]:
                    text_color = "var(--text-muted); text-decoration: line-through;" if item["bought"] else "var(--text);"
                    line = f"<span style='color: {text_color}'>{item['name']}</span>"
                    if item.get("count", 1) > 1:
                        line += f"<span class='qty-badge'>×{item['count']}</span>"
                    if norm_name in SPECIAL_NOTES:
                        line += f"<span class='note-badge'>🏪 {SPECIAL_NOTES[norm_name]}</span>"
                    st.markdown(line, unsafe_allow_html=True)

                with row_cols[2]:
                    if img_path and os.path.exists(img_path):
                        st.image(img_path, width=36)

                with row_cols[3]:
                    with st.popover("📷"):
                        st.write(f"תמונה עבור: {item['name']}")
                        uploaded = st.file_uploader("תמונה", type=["png", "jpg", "jpeg"], key=f"upl_{key_base}", label_visibility="collapsed")
                        if uploaded is not None:
                            os.makedirs(IMAGES_DIR, exist_ok=True)
                            ext = uploaded.name.split(".")[-1]
                            path = os.path.join(IMAGES_DIR, f"{norm_name}.{ext}")
                            with open(path, "wb") as f:
                                f.write(uploaded.getbuffer())
                            product_images[norm_name] = path
                            save_product_images(product_images)
                            st.rerun()

                if checked != item["bought"]:
                    st.session_state.shopping_items[idx]["bought"] = checked
                    st.rerun()

    if st.session_state.show_print_view:
        st.write("---")
        st.markdown(f"<div class='print-area'>{build_print_html(st.session_state.shopping_items)}</div>", unsafe_allow_html=True)
        st.caption("💡 לחצו Ctrl+P (או Cmd+P במק) כדי להדפיס רק את הרשימה הזו")
        st.download_button(
            "⬇️ הורידו כקובץ טקסט",
            data=build_print_text(st.session_state.shopping_items),
            file_name="רשימת_קניות.txt",
            mime="text/plain"
        )