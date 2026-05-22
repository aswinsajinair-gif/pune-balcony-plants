"""
Pune Balcony · Plant Care Dashboard
─────────────────────────────────────
Dark only · Gemini 2.5 Flash Vision · Supabase Postgres + Storage
AI plant identification · Health analysis · Season-aware care · Photo progress
"""

import streamlit as st
import psycopg2
import psycopg2.extras
import urllib.parse
import json
import base64
import io
import datetime
import urllib.request
from PIL import Image
from google import genai
from google.genai import types

GEMINI_MODEL = "gemini-2.5-flash"

st.set_page_config(
    page_title="Pune Balcony · Plant Care",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── DESIGN TOKENS ─────────────────────────────────────────────────────────────
BG     = "#0a0c0f"
SURF   = "#111318"
SURF2  = "#181c22"
SURF3  = "#1f2329"
BORDER = "rgba(255,255,255,0.07)"
BORD2  = "rgba(255,255,255,0.13)"
T1     = "#e2ddd4"
T2     = "#9a9488"
T3     = "#5a564f"

G   = "#7da87b"   # sage green
Gr2 = "#a8c5a0"   # light sage
A   = "#c9a84c"   # amber / gold
R   = "#c0533a"   # terracotta red
B   = "#5b8fb9"   # muted blue
Pu  = "#8e7bb5"   # dusty purple
Te  = "#5aa8a0"   # teal

SEASON_COLORS = {
    "summer":  ("#c0533a", "rgba(192,83,58,0.15)"),
    "monsoon": ("#5b8fb9", "rgba(91,143,185,0.15)"),
    "winter":  ("#8e7bb5", "rgba(142,123,181,0.15)"),
}
CAT_COLORS = {
    "watering": ("#5b8fb9", "rgba(91,143,185,0.18)"),
    "pruning":  ("#7da87b", "rgba(125,168,123,0.18)"),
    "sunlight": ("#c9a84c", "rgba(201,168,76,0.18)"),
    "npk":      ("#8e7bb5", "rgba(142,123,181,0.18)"),
    "spray":    ("#5aa8a0", "rgba(90,168,160,0.18)"),
}
ZONE_META = {
    "frontline": {"icon": "🌅", "label": "Frontline Railing",        "color": R},
    "backwall":  {"icon": "🍃", "label": "Back Wall",                 "color": A},
    "shelf":     {"icon": "📦", "label": "Shelf Rack · West Balcony", "color": G},
    "indoor":    {"icon": "🏠", "label": "Indoors",                   "color": Pu},
}
ZONE_ORDER = ["frontline", "backwall", "shelf", "indoor"]
SEASONS    = ["summer", "monsoon", "winter"]
CATS       = ["watering", "pruning", "sunlight", "npk", "spray"]
CAT_ICONS  = {"watering": "💧", "pruning": "✂️", "sunlight": "☀️", "npk": "🌱", "spray": "💦"}
CAT_LABELS = {"watering": "Watering", "pruning": "Pruning", "sunlight": "Sunlight", "npk": "NPK", "spray": "Misting"}

# ── CSS ───────────────────────────────────────────────────────────────────────
st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,300;0,400;0,500;0,600;1,300;1,400&family=JetBrains+Mono:wght@300;400;500&display=swap');
*,*::before,*::after{{box-sizing:border-box;margin:0;padding:0;}}
html,body,[class*="css"]{{font-family:'Cormorant Garamond',Georgia,serif!important;}}
[data-testid="stAppViewContainer"]{{background:{BG}!important;}}
[data-testid="stHeader"]{{background:{BG}!important;border-bottom:1px solid {BORDER};}}
[data-testid="stMainBlockContainer"]{{padding:0!important;max-width:100%!important;}}
[data-testid="stSidebar"]{{background:{SURF}!important;border-right:1px solid {BORDER}!important;}}
[data-testid="stSidebar"]>div{{padding:1rem 0.85rem;}}
[data-testid="stSidebar"] *{{color:{T1}!important;}}
section[data-testid="stSidebar"] .stButton>button{{width:100%;text-align:left;}}
#MainMenu,footer,.stDeployButton{{visibility:hidden;height:0;}}
p,span,div,li,label{{color:{T1};}}

/* Inputs */
[data-testid="stSidebar"] input,[data-testid="stSidebar"] textarea,[data-testid="stSidebar"] select{{
  background:{SURF2}!important;border:1px solid {BORDER}!important;
  border-radius:8px!important;color:{T1}!important;
  font-family:'JetBrains Mono',monospace!important;font-size:12px!important;
}}
[data-testid="stFileUploader"]{{background:{SURF2}!important;border:1.5px dashed {BORDER}!important;border-radius:10px!important;}}
.stSelectbox>div>div{{background:{SURF2}!important;border:1px solid {BORDER}!important;border-radius:8px!important;color:{T1}!important;}}
.stTextInput>div>div>input,.stTextArea>div>div>textarea{{
  background:{SURF2}!important;border:1px solid {BORDER}!important;
  border-radius:8px!important;color:{T1}!important;
  font-family:'Cormorant Garamond',serif!important;font-size:14px!important;
}}
.stTextInput>div>div>input:focus,.stTextArea>div>div>textarea:focus{{border-color:{G}!important;}}

/* Buttons */
.stButton>button{{
  background:{SURF2}!important;color:{T2}!important;
  border:1px solid {BORDER}!important;border-radius:8px!important;
  font-family:'JetBrains Mono',monospace!important;font-size:11px!important;
  font-weight:400!important;letter-spacing:0.05em!important;
  transition:all .18s ease!important;
}}
.stButton>button:hover{{border-color:{BORD2}!important;color:{T1}!important;background:{SURF3}!important;}}
.stButton>button[kind="primary"]{{
  background:rgba(125,168,123,0.18)!important;
  border-color:{G}!important;color:{Gr2}!important;
}}
.stButton>button[kind="primary"]:hover{{background:rgba(125,168,123,0.3)!important;}}

/* Expander */
[data-testid="stExpander"]{{background:{SURF}!important;border:1px solid {BORDER}!important;border-radius:10px!important;}}
[data-testid="stExpander"] summary{{color:{T2}!important;font-family:'JetBrains Mono',monospace!important;font-size:11px!important;}}
hr{{border-color:{BORDER}!important;opacity:1!important;margin:0.5rem 0!important;}}

/* ── SITE HEADER ── */
.site-header{{
  padding:28px 28px 20px;border-bottom:1px solid {BORDER};
  display:flex;align-items:flex-end;justify-content:space-between;
  flex-wrap:wrap;gap:12px;
  background:linear-gradient(180deg,rgba(255,255,255,0.018) 0%,transparent 100%);
}}
.header-eyebrow{{font-family:'JetBrains Mono',monospace;font-size:9px;letter-spacing:0.3em;color:{T3};text-transform:uppercase;margin-bottom:6px;}}
.header-h1{{font-size:clamp(20px,3.5vw,30px);font-weight:300;letter-spacing:0.04em;color:{T1};line-height:1.1;}}
.header-h1 em{{font-style:italic;color:{G};}}
.header-stats{{display:flex;gap:18px;align-items:flex-end;}}
.stat{{text-align:right;}}
.stat-num{{font-family:'JetBrains Mono',monospace;font-size:20px;color:{T1};font-weight:300;}}
.stat-lbl{{font-family:'JetBrains Mono',monospace;font-size:9px;color:{T3};letter-spacing:0.2em;text-transform:uppercase;}}

/* ── ZONE SECTION ── */
.zone-section{{margin-bottom:28px;}}
.zone-header{{
  display:flex;align-items:center;gap:10px;
  padding:9px 14px;border-radius:10px;margin-bottom:12px;border:1px solid;
}}
.zone-name{{font-family:'JetBrains Mono',monospace;font-size:10px;letter-spacing:0.08em;text-transform:uppercase;font-weight:500;}}
.zone-list{{font-family:'JetBrains Mono',monospace;font-size:9px;color:{T3};margin-left:auto;}}

/* ── PLANT CARD ── */
.plant-card{{
  border-radius:10px;padding:15px;
  background:linear-gradient(145deg,rgba(255,255,255,0.03),rgba(255,255,255,0.008));
  border:1px solid;position:relative;overflow:hidden;
  transition:transform 0.2s,box-shadow 0.25s;
  margin-bottom:2px;
}}
.plant-card:hover{{transform:translateY(-1px);box-shadow:0 8px 28px rgba(0,0,0,0.35);}}
.card-accent{{position:absolute;top:0;left:0;right:0;height:2px;}}
.card-header{{display:flex;align-items:flex-start;gap:10px;margin-bottom:10px;}}
.card-emoji{{
  width:38px;height:38px;border-radius:8px;flex-shrink:0;
  display:flex;align-items:center;justify-content:center;font-size:19px;border:1px solid;
}}
.card-name{{font-size:14px;font-weight:500;color:{T1};line-height:1.2;margin-bottom:2px;letter-spacing:0.01em;}}
.card-bot{{font-size:10px;color:{T3};font-style:italic;margin-bottom:2px;}}
.card-zone{{font-family:'JetBrains Mono',monospace;font-size:9px;letter-spacing:0.06em;}}
.badges{{display:flex;flex-wrap:wrap;gap:3px;margin-top:3px;}}
.badge{{font-family:'JetBrains Mono',monospace;font-size:8px;padding:2px 6px;border-radius:3px;letter-spacing:0.05em;border:1px solid;white-space:nowrap;}}
.badge-repot{{background:rgba(192,83,58,0.2);border-color:{R};color:#ff9070;}}
.badge-warn{{background:rgba(201,168,76,0.2);border-color:{A};color:#ffe080;}}
.badge-sick{{background:rgba(192,83,58,0.15);border-color:{R};color:#ffaaaa;}}
.badge-indoor{{background:rgba(142,123,181,0.15);border-color:{Pu};color:#c0b0ff;}}
.badge-mini{{background:rgba(125,168,123,0.15);border-color:{G};color:#90e890;}}
.badge-ai{{background:rgba(90,168,160,0.15);border-color:{Te};color:#90e0d8;}}

/* Alert banners */
.alert-warn{{margin-bottom:9px;padding:7px 10px;border-radius:6px;font-size:10.5px;line-height:1.55;font-family:'JetBrains Mono',monospace;background:rgba(201,168,76,0.08);border:1px solid rgba(201,168,76,0.3);color:#e8cc70;}}
.alert-sick{{margin-bottom:9px;padding:7px 10px;border-radius:6px;font-size:10.5px;line-height:1.55;font-family:'JetBrains Mono',monospace;background:rgba(192,83,58,0.08);border:1px solid rgba(192,83,58,0.3);color:#f0a0a0;}}

/* Care freq badge */
.care-freq{{
  display:inline-flex;align-items:center;gap:5px;
  padding:4px 10px;border-radius:20px;font-family:'JetBrains Mono',monospace;
  font-size:10px;margin-bottom:7px;border:1px solid;
}}
.care-detail{{font-size:12px;color:{T2};line-height:1.7;font-weight:300;}}

/* Photo area */
.photo-strip{{display:flex;gap:6px;margin-bottom:10px;}}
.photo-slot{{
  flex:1;border-radius:6px;overflow:hidden;border:1px dashed rgba(255,255,255,0.1);
  background:rgba(255,255,255,0.015);min-height:72px;
  display:flex;flex-direction:column;align-items:center;justify-content:center;
}}
.photo-slot img{{width:100%;height:auto;display:block;border-radius:6px;}}
.photo-lbl{{font-family:'JetBrains Mono',monospace;font-size:8px;letter-spacing:0.12em;color:{T3};margin-top:4px;}}
.photo-icon{{font-size:16px;opacity:0.25;}}

/* Legend */
.legend{{margin-top:24px;padding:14px 16px;background:{SURF};border:1px solid {BORDER};border-radius:10px;}}
.legend-title{{font-family:'JetBrains Mono',monospace;font-size:9px;letter-spacing:0.25em;text-transform:uppercase;color:{T3};margin-bottom:10px;}}
.legend-grid{{display:flex;flex-wrap:wrap;gap:8px;}}
.legend-item{{flex:1 1 160px;padding:9px 11px;border-radius:6px;border:1px solid;}}
.legend-zone{{font-size:11px;font-weight:500;margin-bottom:2px;}}
.legend-plants{{font-family:'JetBrains Mono',monospace;font-size:9px;color:{T2};line-height:1.5;}}
.legend-desc{{font-size:10px;color:{T3};margin-top:2px;font-style:italic;}}

/* Footer */
.footer{{text-align:center;padding:18px;font-family:'JetBrains Mono',monospace;font-size:9px;color:{T3};letter-spacing:0.2em;border-top:1px solid {BORDER};margin-top:32px;}}

/* Sidebar cards */
.sp{{background:{SURF2};border:1px solid {BORDER};border-radius:10px;padding:.75rem .9rem;margin-bottom:.7rem;}}
.sp-n{{font-size:13px;font-weight:500;color:{T1};margin-bottom:3px;font-family:'JetBrains Mono',monospace;}}
.sp-m{{font-size:11px;color:{T2};line-height:1.75;font-family:'JetBrains Mono',monospace;}}

/* Season/care controls in sidebar */
.ctrl-label{{font-family:'JetBrains Mono',monospace;font-size:9px;letter-spacing:0.22em;color:{T3};text-transform:uppercase;margin-bottom:5px;}}
.pill-row{{display:flex;flex-direction:column;gap:3px;margin-bottom:10px;}}

/* AI result card */
.ai-card{{background:{SURF2};border:1px solid rgba(90,168,160,0.3);border-radius:10px;padding:14px;margin:8px 0;}}
.ai-card-title{{font-family:'JetBrains Mono',monospace;font-size:9px;letter-spacing:0.15em;text-transform:uppercase;color:{Te};margin-bottom:8px;}}
.ai-card-body{{font-size:13px;color:{T2};line-height:1.65;}}

/* Health status colours */
.health-good{{color:#7da87b;font-family:'JetBrains Mono',monospace;font-size:10px;}}
.health-warn{{color:{A};font-family:'JetBrains Mono',monospace;font-size:10px;}}
.health-bad{{color:{R};font-family:'JetBrains Mono',monospace;font-size:10px;}}

/* Table view */
.tbl{{width:100%;border-collapse:separate;border-spacing:0 4px;font-size:12px;}}
.tbl th{{text-align:left;padding:5px 11px;color:{T3};font-family:'JetBrains Mono',monospace;font-size:9px;letter-spacing:0.2em;text-transform:uppercase;font-weight:400;border-bottom:1px solid {BORDER};}}
.tbl td{{padding:10px 11px;background:{SURF};vertical-align:top;}}
.tbl tr td:first-child{{border-radius:10px 0 0 10px;border-left:2px solid;}}
.tbl tr td:last-child{{border-radius:0 10px 10px 0;color:{T2};line-height:1.65;font-size:11.5px;}}
.tbl-name{{color:{T1};font-weight:500;font-size:13px;}}
.tbl-bot{{color:{T3};font-size:9.5px;font-style:italic;}}
.tbl-freq{{display:inline-block;padding:3px 9px;border-radius:14px;font-family:'JetBrains Mono',monospace;font-size:10px;border:1px solid;white-space:nowrap;}}

/* Main content padding */
.main-content{{padding:18px 24px 40px;}}

/* Section label */
.sec-label{{font-family:'JetBrains Mono',monospace;font-size:9px;letter-spacing:0.25em;text-transform:uppercase;color:{T3};padding:18px 0 8px;border-bottom:1px solid {BORDER};margin-bottom:14px;}}
</style>
""", unsafe_allow_html=True)

# ── DATABASE ──────────────────────────────────────────────────────────────────
def get_conn():
    url = st.secrets["SUPABASE_URL"]
    p   = urllib.parse.urlparse(url)
    return psycopg2.connect(
        host=p.hostname, port=p.port or 5432,
        dbname=p.path.lstrip("/"), user=p.username,
        password=urllib.parse.unquote(p.password),
        sslmode="require"
    )

def init_db():
    conn = get_conn(); cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS plants (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            botanical TEXT DEFAULT '',
            emoji TEXT DEFAULT '🌿',
            color TEXT DEFAULT '#7da87b',
            zone TEXT DEFAULT 'frontline',
            zone_label TEXT DEFAULT '',
            pot_note TEXT DEFAULT '',
            pot_alert BOOLEAN DEFAULT FALSE,
            mini_badge BOOLEAN DEFAULT FALSE,
            indoor_badge BOOLEAN DEFAULT FALSE,
            warn_msg TEXT DEFAULT '',
            sick_msg TEXT DEFAULT '',
            care JSONB DEFAULT '{}',
            photo_before TEXT DEFAULT '',
            photo_after TEXT DEFAULT '',
            photo_before_url TEXT DEFAULT '',
            photo_after_url TEXT DEFAULT '',
            ai_identified BOOLEAN DEFAULT FALSE,
            health_status TEXT DEFAULT 'unknown',
            health_notes TEXT DEFAULT '',
            last_ai_analysis TIMESTAMP,
            created_at TIMESTAMP DEFAULT now(),
            updated_at TIMESTAMP DEFAULT now()
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS care_logs (
            id SERIAL PRIMARY KEY,
            plant_id TEXT REFERENCES plants(id) ON DELETE CASCADE,
            action_type TEXT NOT NULL,
            note TEXT DEFAULT '',
            season TEXT DEFAULT '',
            logged_at TIMESTAMP DEFAULT now()
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS app_settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        )
    """)
    conn.commit(); cur.close(); conn.close()

def upsert_plant(p: dict):
    conn = get_conn(); cur = conn.cursor()
    cur.execute("""
        INSERT INTO plants (
            id,name,botanical,emoji,color,zone,zone_label,pot_note,
            pot_alert,mini_badge,indoor_badge,warn_msg,sick_msg,care,
            photo_before,photo_after,photo_before_url,photo_after_url,
            ai_identified,health_status,health_notes,last_ai_analysis,updated_at
        ) VALUES (
            %(id)s,%(name)s,%(botanical)s,%(emoji)s,%(color)s,%(zone)s,%(zone_label)s,%(pot_note)s,
            %(pot_alert)s,%(mini_badge)s,%(indoor_badge)s,%(warn_msg)s,%(sick_msg)s,%(care)s,
            %(photo_before)s,%(photo_after)s,%(photo_before_url)s,%(photo_after_url)s,
            %(ai_identified)s,%(health_status)s,%(health_notes)s,%(last_ai_analysis)s,now()
        )
        ON CONFLICT (id) DO UPDATE SET
            name=EXCLUDED.name, botanical=EXCLUDED.botanical,
            emoji=EXCLUDED.emoji, color=EXCLUDED.color,
            zone=EXCLUDED.zone, zone_label=EXCLUDED.zone_label,
            pot_note=EXCLUDED.pot_note, pot_alert=EXCLUDED.pot_alert,
            mini_badge=EXCLUDED.mini_badge, indoor_badge=EXCLUDED.indoor_badge,
            warn_msg=EXCLUDED.warn_msg, sick_msg=EXCLUDED.sick_msg,
            care=EXCLUDED.care, photo_before=EXCLUDED.photo_before,
            photo_after=EXCLUDED.photo_after,
            photo_before_url=EXCLUDED.photo_before_url,
            photo_after_url=EXCLUDED.photo_after_url,
            ai_identified=EXCLUDED.ai_identified,
            health_status=EXCLUDED.health_status,
            health_notes=EXCLUDED.health_notes,
            last_ai_analysis=EXCLUDED.last_ai_analysis,
            updated_at=now()
    """, p)
    conn.commit(); cur.close(); conn.close()

def load_all_plants() -> list:
    conn = get_conn(); cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute("SELECT * FROM plants ORDER BY zone, name")
    rows = cur.fetchall()
    cur.close(); conn.close()
    return [dict(r) for r in rows]

def delete_plant(plant_id: str):
    conn = get_conn(); cur = conn.cursor()
    cur.execute("DELETE FROM plants WHERE id = %s", (plant_id,))
    conn.commit(); cur.close(); conn.close()

def log_action(plant_id: str, action_type: str, note: str = "", season: str = ""):
    conn = get_conn(); cur = conn.cursor()
    cur.execute(
        "INSERT INTO care_logs (plant_id,action_type,note,season) VALUES (%s,%s,%s,%s)",
        (plant_id, action_type, note, season)
    )
    conn.commit(); cur.close(); conn.close()

def load_settings() -> dict:
    try:
        conn = get_conn(); cur = conn.cursor()
        cur.execute("SELECT key, value FROM app_settings")
        rows = cur.fetchall(); cur.close(); conn.close()
        result = {}
        for k, v in rows:
            try:    result[k] = json.loads(v)
            except: result[k] = v
        return result
    except Exception:
        return {}

def save_setting(key: str, value) -> None:
    conn = get_conn(); cur = conn.cursor()
    cur.execute("""
        INSERT INTO app_settings (key, value) VALUES (%s, %s)
        ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value
    """, (key, json.dumps(value)))
    conn.commit(); cur.close(); conn.close()

# ── SUPABASE STORAGE ──────────────────────────────────────────────────────────
def upload_photo_to_storage(image_bytes: bytes, path: str) -> str:
    """Upload image bytes to Supabase Storage, return public URL."""
    try:
        project_url = st.secrets["SUPABASE_PROJECT_URL"]
        anon_key    = st.secrets["SUPABASE_ANON_KEY"]
        bucket      = "plant-photos"
        upload_url  = f"{project_url}/storage/v1/object/{bucket}/{path}"

        req = urllib.request.Request(
            upload_url,
            data=image_bytes,
            method="POST",
            headers={
                "Authorization": f"Bearer {anon_key}",
                "Content-Type": "image/jpeg",
                "x-upsert": "true",
            }
        )
        with urllib.request.urlopen(req) as resp:
            resp.read()

        public_url = f"{project_url}/storage/v1/object/public/{bucket}/{path}"
        return public_url
    except Exception as e:
        return ""

def compress_image(uploaded_file, max_width: int = 900) -> bytes:
    """Resize and compress image to JPEG bytes."""
    img = Image.open(uploaded_file)
    if img.mode in ("RGBA", "P"):
        img = img.convert("RGB")
    if img.width > max_width:
        ratio  = max_width / img.width
        img    = img.resize((max_width, int(img.height * ratio)), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=80, optimize=True)
    return buf.getvalue()

def image_to_base64(image_bytes: bytes) -> str:
    return base64.b64encode(image_bytes).decode()

# ── GEMINI ────────────────────────────────────────────────────────────────────
def get_gemini_key() -> str:
    try:    return st.secrets["GEMINI_API_KEY"]
    except: return st.session_state.get("gemini_api_key", "")

def gemini_client():
    return genai.Client(api_key=get_gemini_key())

IDENTIFY_PROMPT = """You are an expert botanist and plant care specialist for Pune, Maharashtra, India (west-facing high-rise balcony, extreme summer heat 38-44°C, intense monsoon, mild winter).

Identify this plant and return ONLY raw JSON — no markdown, no explanation, nothing else.

{
  "name": "common name",
  "botanical": "botanical name",
  "emoji": "single emoji",
  "color": "#hex accent colour (earthy/botanical tone)",
  "confidence": "high/medium/low",
  "notes": "1-2 sentence identification notes",
  "care": {
    "summer":  {"watering":{"freq":"","icon":"","detail":""},"pruning":{"freq":"","icon":"","detail":""},"sunlight":{"freq":"","icon":"","detail":""},"npk":{"freq":"","icon":"","detail":""},"spray":{"freq":"","icon":"","detail":""}},
    "monsoon": {"watering":{"freq":"","icon":"","detail":""},"pruning":{"freq":"","icon":"","detail":""},"sunlight":{"freq":"","icon":"","detail":""},"npk":{"freq":"","icon":"","detail":""},"spray":{"freq":"","icon":"","detail":""}},
    "winter":  {"watering":{"freq":"","icon":"","detail":""},"pruning":{"freq":"","icon":"","detail":""},"sunlight":{"freq":"","icon":"","detail":""},"npk":{"freq":"","icon":"","detail":""},"spray":{"freq":"","icon":"","detail":""}}
  }
}

Rules for care:
- All advice must be specific to Pune climate and west-facing balcony conditions.
- summer: Mar-May, peak heat 38-44°C, intense western afternoon sun.
- monsoon: Jun-Oct, high humidity, heavy rain, gale winds.
- winter: Nov-Feb, mild 12-25°C, excellent growing weather.
- icon field: use emoji icons (💧💧💧 for frequent, 💧 for infrequent, 🚫💦 for no misting, etc).
- detail field: 2-4 sentences of specific, actionable care instructions.
- If plant is not clearly identifiable, still provide a best-guess JSON with low confidence."""

HEALTH_PROMPT = """You are an expert plant health diagnostician. Analyse this plant photo and return ONLY raw JSON.

{
  "health_status": "healthy/warning/critical",
  "health_score": 0-100,
  "observations": ["observation 1", "observation 2"],
  "issues": ["issue if any"],
  "immediate_actions": ["action 1", "action 2"],
  "updated_care_notes": "1-2 sentences of updated care advice based on what you see",
  "sick_msg": "if health_status is warning or critical, a concise alert message for the dashboard card. Empty string if healthy."
}

Be specific about visible symptoms: leaf colour, texture, spots, wilting, pest signs, root exposure, pot condition."""

def identify_plant(image_bytes: bytes) -> dict:
    """Send image to Gemini, parse plant identification JSON."""
    client = gemini_client()
    img_part = types.Part.from_bytes(data=image_bytes, mime_type="image/jpeg")
    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=[IDENTIFY_PROMPT, img_part],
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.1
        )
    )
    txt = response.text
    s = txt.find("{"); e = txt.rfind("}") + 1
    if s == -1: raise ValueError(f"No JSON in response: {txt[:300]}")
    return json.loads(txt[s:e])

def analyse_health(image_bytes: bytes) -> dict:
    """Send image to Gemini for health analysis."""
    client = gemini_client()
    img_part = types.Part.from_bytes(data=image_bytes, mime_type="image/jpeg")
    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=[HEALTH_PROMPT, img_part],
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.1
        )
    )
    txt = response.text
    s = txt.find("{"); e = txt.rfind("}") + 1
    if s == -1: raise ValueError(f"No JSON in response: {txt[:300]}")
    return json.loads(txt[s:e])

def get_ai_care_advice(plant: dict, season: str, category: str) -> str:
    """Ask Gemini for updated, contextual care advice for a specific plant + season + category."""
    client = gemini_client()
    prompt = f"""You are a plant care expert for Pune, Maharashtra (west-facing high-rise balcony).

Plant: {plant['name']} ({plant['botanical']})
Zone: {plant['zone_label']}
Season: {season}
Care category: {category}
Pot: {plant.get('pot_note', 'unknown')}
Current health: {plant.get('health_status', 'unknown')}
Health notes: {plant.get('health_notes', '')}

Give specific, actionable {category} advice for {season} in 3-5 sentences.
Consider Pune's climate: summer 38-44°C intense west sun, monsoon high humidity + gale winds, mild winter.
Be direct and practical. No preamble."""
    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=[prompt],
        config=types.GenerateContentConfig(temperature=0.2)
    )
    return response.text.strip()

# ── DEFAULT PLANT DATA (seeded from v5 HTML) ──────────────────────────────────
DEFAULT_PLANTS = [
  {"id":"p1","name":"Lal Champa","botanical":"Plumeria rubra","emoji":"🌺","color":"#e8574a","zone":"frontline","zone_label":"Frontline Railing","pot_alert":True,"warn_msg":"","sick_msg":"","indoor_badge":False,"mini_badge":False,"pot_note":"35cm W × 32cm H — CRITICAL: severely undersized for 210cm tree","ai_identified":False,"health_status":"unknown","health_notes":"","photo_before":"","photo_after":"","photo_before_url":"","photo_after_url":"","last_ai_analysis":None,"care":{"summer":{"watering":{"freq":"Daily","icon":"💧💧💧","detail":"Water deeply every morning before 9 AM. Ensure full drainage — never let pot sit in collected water. In peak heat waves above 40°C, a second light watering at 4 PM is acceptable. Always at soil level, never overhead."},"pruning":{"freq":"Pre-season (March)","icon":"✂️","detail":"Prune in early March before new flush. Remove dead/crossing branches. Cut back to 2–3 nodes above old wood. Apply turmeric paste or cinnamon on cuts. Wear gloves — latex sap irritates skin."},"sunlight":{"freq":"Full Direct Sun — 6+ hrs","icon":"☀️☀️☀️","detail":"Keep pressed against the frontline railing. Maximum western sun exposure is what this plant demands. No shading ever needed. Strong direct light drives flowering — this is peak bloom season."},"npk":{"freq":"Every 3 weeks","icon":"🌱","detail":"Low-N, high-P-K: NPK 10-30-20 or Plumeria bloom booster. Organic: bone meal + banana peel compost tea. Avoid excess nitrogen — causes leaf growth at the expense of flowers."},"spray":{"freq":"No misting — ever","icon":"🚫💦","detail":"NEVER mist Plumeria. Wet foliage in intense summer heat causes black tip fungus and rust. Clean foliage only with a dry cloth if dusty. All water strictly at soil level."}},"monsoon":{"watering":{"freq":"Every 3–4 days","icon":"💧","detail":"CRITICAL: Reduce drastically. Only water when top 3 inches are completely dry. Monsoon rain often suffices. Elevate pot on bricks for drainage air gap. Root rot is the #1 monsoon killer for Plumeria."},"pruning":{"freq":"Avoid","icon":"🚫✂️","detail":"Do NOT prune in monsoon. High humidity + open cuts = fungal infection. Only remove actively blackening or diseased stems immediately."},"sunlight":{"freq":"Max available","icon":"🌤️","detail":"Keep at railing. Move temporarily under roof overhang during gale-force wind events. Restore to full sun once storm passes."},"npk":{"freq":"Pause (Jun–Aug)","icon":"⏸️","detail":"Stop all fertilizing June through August. Resume in September with potassium-heavy hardening feed (NPK 0-10-30)."},"spray":{"freq":"Strictly avoid","icon":"🚫💦","detail":"NO misting or spraying in monsoon. Ambient humidity is dangerously high for Plumeria. Additional foliar moisture accelerates black tip fungus."}},"winter":{"watering":{"freq":"Every 7–10 days","icon":"💧","detail":"Plant enters full dormancy — leaves will drop completely. Water very sparingly to prevent root desiccation. Check 3 inches deep; water only if bone dry."},"pruning":{"freq":"Late February","icon":"✂️✂️","detail":"Best structural pruning season. Cut aggressively to shape in late February before spring flush. Up to 40% of canopy can be removed. More cut tips = more blooming branch ends next season."},"sunlight":{"freq":"Full winter sun","icon":"🌞","detail":"Keep at frontline railing all winter. Pune's mild winter sun is beneficial and non-damaging. Move indoors only below 10°C overnight — rare in Pune."},"npk":{"freq":"None (Nov–Jan)","icon":"💤","detail":"No fertilizing during full dormancy. Resume full schedule in March with spring flush."},"spray":{"freq":"None during dormancy","icon":"💤","detail":"No misting or spraying during winter dormancy. When new leaves emerge in March, assess whether a preventive neem oil spray is warranted."}}}},
  {"id":"p2","name":"White Champa","botanical":"Plumeria pudica","emoji":"🤍","color":"#7c9e87","zone":"frontline","zone_label":"Frontline Railing","pot_alert":False,"warn_msg":"","sick_msg":"","indoor_badge":False,"mini_badge":False,"pot_note":"35cm W × 32cm H — adequate this season; upgrade next year","ai_identified":False,"health_status":"unknown","health_notes":"","photo_before":"","photo_after":"","photo_before_url":"","photo_after_url":"","last_ai_analysis":None,"care":{"summer":{"watering":{"freq":"Daily","icon":"💧💧💧","detail":"Daily deep watering before 9 AM. Pudica's semi-succulent stems tolerate one missed day better than rubra, but do not skip more than 1 day in peak heat. Perfect drainage is non-negotiable."},"pruning":{"freq":"Pinch tips in April","icon":"✂️","detail":"Tip-pinch stem ends in April to encourage dense branching. Pudica blooms at new growth tips — more pinched tips = more bloom clusters."},"sunlight":{"freq":"Full Direct Sun — 5–6+ hrs","icon":"☀️☀️☀️","detail":"Thrives at frontline railing. More drought and sun-adapted than rubra. Minimum 5–6 hours direct western sun for prolific white blooming."},"npk":{"freq":"Every 3 weeks","icon":"🌱","detail":"NPK 10-30-20 or Plumeria bloom booster. Organic: bone meal + banana peel tea. Add seaweed extract once a month as micronutrient supplement."},"spray":{"freq":"No misting — ever","icon":"🚫💦","detail":"Never mist Plumeria pudica. Wet foliage invites fungal rust and stem rot at leaf axils. Strictly soil-level watering only."}},"monsoon":{"watering":{"freq":"Every 4–5 days","icon":"💧","detail":"Pudica stores more water in its succulent stems. Err strongly on the dry side in monsoon. Water only when top 4 inches of soil are fully dry."},"pruning":{"freq":"Avoid","icon":"🚫✂️","detail":"No pruning in monsoon. Pudica's milky latex sap at cut sites is susceptible to sooty mold in high humidity."},"sunlight":{"freq":"Max available","icon":"🌤️","detail":"Keep at frontline. Lower height makes it more wind-stable than rubra. Add bricks on pot edges as ballast if severe gale warnings."},"npk":{"freq":"Pause (Jun–Aug)","icon":"⏸️","detail":"Pause June–August. Resume in September/October with a single potassium-heavy dose (NPK 0-10-30)."},"spray":{"freq":"Strictly avoid","icon":"🚫💦","detail":"No misting in monsoon. Monitor for rust: orange powdery pustules on leaf undersides."}},"winter":{"watering":{"freq":"Every 10–12 days","icon":"💧","detail":"Pudica is semi-evergreen and may retain leaves longer into winter. Reduce but don't eliminate if foliage persists. Water only when soil is bone dry to 3 inches depth."},"pruning":{"freq":"Nov–Feb (light shaping)","icon":"✂️","detail":"Light structural shaping in November as growth slows. Tip-pinching and directional pruning to set branch architecture for next spring bloom flush."},"sunlight":{"freq":"Full winter sun","icon":"🌞","detail":"Keep at railing all winter. If plant retains leaves, it will photosynthesize actively in Pune's mild winter sun."},"npk":{"freq":"None","icon":"💤","detail":"No fertilizing during dormancy. Resume with nitrogen-led NPK 20-10-10 in March as new leaf flush initiates."},"spray":{"freq":"None during dormancy","icon":"💤","detail":"No spraying in winter dormancy. When new leaves emerge in March, a single diluted neem oil spray is a good preventive start."}}}},
  {"id":"p3","name":"Lemon Tree","botanical":"Citrus limon","emoji":"🍋","color":"#eab308","zone":"frontline","zone_label":"Frontline Railing","pot_alert":False,"warn_msg":"","sick_msg":"","indoor_badge":False,"mini_badge":False,"pot_note":"35cm W × 32cm H — perfect for current stage","ai_identified":False,"health_status":"unknown","health_notes":"","photo_before":"","photo_after":"","photo_before_url":"","photo_after_url":"","last_ai_analysis":None,"care":{"summer":{"watering":{"freq":"Daily — sometimes twice","icon":"💧💧💧","detail":"Citrus is extremely thirsty in Pune summer heat. Water deeply every morning. On days above 40°C, check at 4 PM — a second light watering may be needed."},"pruning":{"freq":"After harvest (Feb–Mar)","icon":"✂️","detail":"Prune lightly in February–March after fruiting cycle. In summer only remove crossing or dead wood. Remove water shoots promptly year-round."},"sunlight":{"freq":"Full Direct Sun — 5–6 hrs min","icon":"☀️☀️☀️","detail":"Frontline railing is mandatory — at least 5 hours direct western sun daily to fruit productively. Without sufficient direct sun, fruit size and juice content will be poor."},"npk":{"freq":"Every 3 weeks","icon":"🌱","detail":"Vegetative phase (Mar–Apr): NPK 20-10-10. Once flowering (Apr–May): switch to NPK 10-30-20. Add Epsom salt monthly to prevent interveinal yellowing."},"spray":{"freq":"Weekly neem oil spray","icon":"💦💦","detail":"Weekly neem oil spray (5 ml + 1 ml dish soap per litre) controls leaf miner, aphids, scale, whitefly. Monthly copper fungicide (0.1%) prevents citrus canker."}},"monsoon":{"watering":{"freq":"Every 2–3 days","icon":"💧💧","detail":"Reduce from daily as monsoon rains supplement. On heavy rain days skip entirely. Elevate pot on stool or bricks. Never let any saucer hold standing water."},"pruning":{"freq":"Suckers only","icon":"🍂","detail":"Avoid all pruning except immediate removal of water shoots. High humidity makes open Citrus cuts vulnerable to gummosis."},"sunlight":{"freq":"Max available","icon":"🌤️","detail":"Keep at frontline railing. Citrus handles monsoon wind well at 60–70cm height. Do not move to shade."},"npk":{"freq":"Every 6 weeks (light)","icon":"🌱","detail":"Continue light feeding every 6 weeks. Balanced NPK 10-10-10 or diluted vermicompost liquid. Avoid heavy nitrogen."},"spray":{"freq":"Every 10 days — fungicide","icon":"💦💦","detail":"Shift to fungal prevention in monsoon. Spray copper-based fungicide (Bordeaux mixture 0.2%) every 10 days to prevent canker, powdery mildew, and sooty mold."}},"winter":{"watering":{"freq":"Every 3–4 days","icon":"💧","detail":"Citrus does NOT go dormant — it often blooms and sets fruit in Pune's mild winter. Continue regular watering every 3–4 days."},"pruning":{"freq":"Feb–Mar (main season)","icon":"✂️✂️","detail":"Late February to early March is optimal pruning time after the fruiting cycle completes. Open up the canopy for light penetration."},"sunlight":{"freq":"Full winter sun","icon":"🌞","detail":"Keep at railing throughout winter. Pune's mild winter sun is ideal for Citrus — this is the key blooming season."},"npk":{"freq":"Every 4 weeks","icon":"🌱","detail":"Do NOT pause fertilizing for Citrus in winter — it may be actively flowering and fruiting. Use NPK 10-30-20 to support fruit set."},"spray":{"freq":"Every 2–3 weeks","icon":"💦","detail":"Reduce to every 2–3 weeks in winter. Continue neem oil as preventive against scale and mealybug."}}}},
  {"id":"p4","name":"China Doll","botanical":"Radermachera sinica","emoji":"🎋","color":"#5c6bc0","zone":"frontline","zone_label":"Frontline Railing","pot_alert":False,"warn_msg":"⚠️ POSITION RISK: China Doll requires shade. Install a 40–50% shade cloth on the western side, or keep it tucked directly behind the Plumeria canopy.","sick_msg":"","indoor_badge":False,"mini_badge":False,"pot_note":"35cm W × 32cm H — correct for current root mass","ai_identified":False,"health_status":"unknown","health_notes":"","photo_before":"","photo_after":"","photo_before_url":"","photo_after_url":"","last_ai_analysis":None,"care":{"summer":{"watering":{"freq":"Every 2–3 days","icon":"💧💧","detail":"ULTRA-CONSISTENT is critical. China Doll drops leaves if soil goes bone dry OR stays waterlogged. Check soil daily in summer. Water when top 1 inch is dry."},"pruning":{"freq":"March — light pinching only","icon":"✂️","detail":"Tip-pinch lightly in early March to encourage bushy form. Do NOT do heavy pruning in summer heat — leaf drop is the universal stress response."},"sunlight":{"freq":"⚠️ Shield from afternoon sun","icon":"⚠️🌑","detail":"CRITICAL RISK: Position directly behind the 210cm Plumeria rubra canopy. Install 40–50% shade cloth on the western railing side. Morning sun tolerable; 1–5 PM western sun is lethal."},"npk":{"freq":"Every 4 weeks (half-strength)","icon":"🌱","detail":"Balanced NPK 10-10-10 at half dose strictly. Overfeeding produces the exact same leaf drop symptom as underwatering."},"spray":{"freq":"Mist every 2 days (AM only)","icon":"💦💦","detail":"Mist lightly every 2 days before 9 AM using room-temperature water. CRITICAL: never use cold tap water — temperature shock causes immediate leaf drop."}},"monsoon":{"watering":{"freq":"Every 4–5 days","icon":"💧💧","detail":"Maintain a consistent rhythm. Monsoon humidity reduces need slightly but plant still expects reliable moisture pattern."},"pruning":{"freq":"Avoid entirely","icon":"🚫✂️","detail":"Absolutely no pruning in monsoon. Radermachera drops leaves under almost any stress. Zero disturbance."},"sunlight":{"freq":"⚠️ Shield from gale and rain lash","icon":"⚠️🌑","detail":"Gale-force wind and horizontal rain lash at the frontline both cause stress-related leaf drop. If severe storms forecast, temporarily move to the back wall."},"npk":{"freq":"Every 6 weeks","icon":"🌱","detail":"Continue very diluted balanced feed every 6 weeks. Neem oil foliar spray once monthly prevents spider mites."},"spray":{"freq":"Mist twice a week (AM)","icon":"💦","detail":"Continue light misting twice a week in the morning using room-temperature water. Monitor for fungal spotting."}},"winter":{"watering":{"freq":"Every 5–7 days","icon":"💧","detail":"Reduce but maintain consistency. CRITICAL: Always use room-temperature water in winter — cold tap water causes immediate leaf drop from root shock."},"pruning":{"freq":"February only — minimal","icon":"✂️","detail":"Pruning in February only if necessary. Remove only dead or crossing stems. Maximum 10–15% of mass at one time."},"sunlight":{"freq":"Morning light OK — shield PM","icon":"🌤️","detail":"Pune's gentle winter morning light (before 11 AM) is a beneficial boost. The shade cloth can be removed temporarily in Dec–Jan mornings."},"npk":{"freq":"Pause (Nov–Jan)","icon":"💤","detail":"No fertilizing November through January. Resume in February with a very diluted balanced feed."},"spray":{"freq":"Mist once a week (AM)","icon":"💦","detail":"Continue weekly morning misting with room-temperature water. A diluted seaweed spray once a fortnight adds trace elements."}}}},
  {"id":"p5","name":"Cigar Calathea","botanical":"Calathea lutea","emoji":"🍃","color":"#b8860b","zone":"backwall","zone_label":"Back Wall","pot_alert":False,"warn_msg":"","sick_msg":"","indoor_badge":False,"mini_badge":False,"pot_note":"35cm W × 32cm H — good fit; pristine drainage essential","ai_identified":False,"health_status":"unknown","health_notes":"","photo_before":"","photo_after":"","photo_before_url":"","photo_after_url":"","last_ai_analysis":None,"care":{"summer":{"watering":{"freq":"Every 2 days","icon":"💧💧","detail":"Keep soil consistently moist but NEVER waterlogged. Water every 2 days, checking 1 inch deep. Use organic mulch on topsoil to retain moisture."},"pruning":{"freq":"Remove damaged leaves only","icon":"🍂","detail":"No structural pruning. Trim scorched, brown-edged, or yellowing leaves cleanly at the base. Monthly tidying redirects energy to healthy new growth."},"sunlight":{"freq":"Shade — back wall only","icon":"🌿","detail":"Back wall is the correct and ideal position. Zero direct western sun at any time. Bright diffused ambient light is optimal."},"npk":{"freq":"Monthly (half-strength)","icon":"🌱","detail":"Balanced NPK 10-10-10 diluted to half-strength monthly. Calathea is highly sensitive to fertilizer salt accumulation."},"spray":{"freq":"Mist every 2–3 days (AM)","icon":"💦💦","detail":"Calathea loves foliar humidity — biggest misting beneficiary in your collection. Mist the large leaf surfaces lightly every 2–3 days before 9 AM."}},"monsoon":{"watering":{"freq":"Every 3–4 days","icon":"💧💧","detail":"Monsoon ambient humidity significantly reduces watering frequency. Check drainage holes regularly. Calathea thrives in monsoon humidity."},"pruning":{"freq":"Monthly tidy","icon":"🍂","detail":"Remove older lower leaves making soil contact — high monsoon humidity causes soil-contact rot. Monthly trim of yellowing leaves."},"sunlight":{"freq":"Shade — back wall protected","icon":"🌿","detail":"Back wall is perfect in monsoon — protected from gale winds and rain lash. No position change needed."},"npk":{"freq":"Every 6 weeks","icon":"🌱","detail":"Continue half-strength balanced NPK every 6 weeks during monsoon growing season. Neem cake powder monthly prevents fungal gnats."},"spray":{"freq":"No misting needed","icon":"🌿","detail":"Monsoon ambient humidity is sufficient — additional misting is unnecessary and can promote fungal leaf spots."}},"winter":{"watering":{"freq":"Every 4–5 days","icon":"💧","detail":"Reduce frequency as temperatures fall. Soil should be barely moist — never wet. Cold soil + wetness = root rot onset."},"pruning":{"freq":"Minimal","icon":"🍂","detail":"Only remove dead or dying leaves in winter. No additional pruning. Growth slows considerably — let it rest."},"sunlight":{"freq":"Mild morning light OK — back wall","icon":"🌤️","detail":"In Pune's mild winter, shifting slightly forward to catch gentle morning sun (before 11 AM) is actually beneficial."},"npk":{"freq":"Pause (Dec–Jan)","icon":"💤","detail":"Stop fertilizing December–January. Resume in February with a gentle half-strength balanced feed."},"spray":{"freq":"Mist once a week (AM)","icon":"💦","detail":"Continue light weekly misting in winter mornings to compensate for dry balcony air."}}}},
  {"id":"p6","name":"Mini Bougainvillea","botanical":"Bougainvillea glabra","emoji":"🌸","color":"#db2777","zone":"shelf","zone_label":"Shelf Rack · West Balcony","pot_alert":False,"warn_msg":"","sick_msg":"","indoor_badge":False,"mini_badge":True,"pot_note":"10cm W × 13cm H — White dimpled ceramic","ai_identified":False,"health_status":"unknown","health_notes":"","photo_before":"","photo_after":"","photo_before_url":"","photo_after_url":"","last_ai_analysis":None,"care":{"summer":{"watering":{"freq":"Every 3–4 days — drought-stress","icon":"💧","detail":"KEY PRINCIPLE: Bougainvillea flowers most prolifically when mildly drought-stressed. Do NOT water daily. Allow top 2 inches to dry out completely between waterings."},"pruning":{"freq":"After each bloom flush","icon":"✂️","detail":"Prune lightly after each blooming flush. Cut back spent bract stems by one-third just above a node. Regular light tip-pinching maintains the compact silhouette."},"sunlight":{"freq":"Full Direct Sun — top shelf","icon":"☀️☀️☀️","detail":"The top shelf gives maximum direct western sun exposure — ideal for Bougainvillea. Needs minimum 5–6 hours direct sun to bloom."},"npk":{"freq":"Every 3 weeks — bloom formula","icon":"🌱","detail":"Low-nitrogen, high-P-K for bract production: NPK 5-30-20 or flowering plant booster. Avoid nitrogen-heavy feed. Use very diluted doses given the tiny pot."},"spray":{"freq":"No misting","icon":"🚫💦","detail":"Do not mist Bougainvillea. Wet foliage and bracts in intense sun causes fungal issues and bract damage."}},"monsoon":{"watering":{"freq":"Every 5–7 days","icon":"💧","detail":"Dramatically reduce in monsoon. Bougainvillea is extremely rot-prone in waterlogged conditions. If monsoon rains are heavy, may not need supplemental watering at all."},"pruning":{"freq":"Moderate back-cut (June)","icon":"✂️","detail":"Do a moderate pruning back in early June before peak monsoon — cut back by one-third overall. This resets the plant for a post-monsoon autumn bloom flush."},"sunlight":{"freq":"Max available — top shelf","icon":"🌤️","detail":"Keep on the top shelf. The elevated position may be exposed to wind gusts — secure the small pot with a rubber mat underneath to prevent tipping."},"npk":{"freq":"Pause (Jun–Aug)","icon":"⏸️","detail":"Pause fertilizing June–August. Resume in September with potassium-heavy feed (NPK 5-10-30) to push the October–November post-monsoon bloom flush."},"spray":{"freq":"No misting","icon":"🚫💦","detail":"No misting or spraying in monsoon. Monitor for waterlogging signs: leaf yellowing, soft stems."}},"winter":{"watering":{"freq":"Every 7–10 days","icon":"💧","detail":"Reduce significantly in winter. Bougainvillea may enter partial dormancy. Allow soil to go quite dry between waterings."},"pruning":{"freq":"Hard prune (Jan–Feb)","icon":"✂️✂️","detail":"January–February is the best time for a hard structural reset of the miniature form. Cut back significantly — up to 50% — to maintain the bonsai-scale silhouette."},"sunlight":{"freq":"Full winter sun — top shelf","icon":"🌞","detail":"Keep on top shelf through all winter months. Bougainvillea often produces a second bloom flush in December–January in Pune's climate."},"npk":{"freq":"Every 4 weeks (bloom formula)","icon":"🌱","detail":"Continue bloom-formula feed (NPK 5-30-20) every 4 weeks in winter if the plant is actively blooming."},"spray":{"freq":"No misting","icon":"🚫💦","detail":"No misting in winter. In very dry conditions a light wipe of dusty leaves with a barely damp cloth is acceptable."}}}},
  {"id":"p7","name":"Mini Kamini","botanical":"Murraya paniculata 'Minima'","emoji":"🌼","color":"#f97316","zone":"shelf","zone_label":"Shelf Rack · West Balcony","pot_alert":False,"warn_msg":"","sick_msg":"","indoor_badge":False,"mini_badge":True,"pot_note":"10cm W × 13cm H — Yellow scalloped ceramic","ai_identified":False,"health_status":"unknown","health_notes":"","photo_before":"","photo_after":"","photo_before_url":"","photo_after_url":"","last_ai_analysis":None,"care":{"summer":{"watering":{"freq":"Every 2 days — consistent","icon":"💧💧","detail":"Unlike Bougainvillea, Kamini must NOT be drought-stressed. The tiny 10cm pot dries out very quickly on the top shelf in Pune summer heat — check every day."},"pruning":{"freq":"After bloom flush — light trim","icon":"✂️","detail":"Kamini blooms in flushes throughout the warm season. Tip-pinch lightly after each flush to encourage the next cycle. Frequent light pinching maintains compact bushy form."},"sunlight":{"freq":"Direct to High Bright Sun","icon":"☀️☀️","detail":"Top shelf gives ideal exposure. Kamini thrives in direct to bright indirect sun. In peak May heat, afternoon sun above 42°C may stress the tiny pot."},"npk":{"freq":"Every 3 weeks","icon":"🌱","detail":"Balanced NPK 10-10-10 or a light bloom booster. Use quarter-strength doses given the tiny pot volume."},"spray":{"freq":"Mist every 2–3 days (AM)","icon":"💦","detail":"Kamini appreciates light foliar humidity. Mist lightly in early morning every 2–3 days. Never mist during active flowering — water on delicate white flowers causes browning."}},"monsoon":{"watering":{"freq":"Every 3–4 days","icon":"💧💧","detail":"Reduce as monsoon rains supplement. The small 10cm pot drains very fast — ensure the shelf allows free drainage and the pot never sits in standing water."},"pruning":{"freq":"Light trim (June & September)","icon":"✂️","detail":"A light trim in early June and again in September resets the bloom cycle. September trimming sets up the October–November fragrant flush."},"sunlight":{"freq":"Bright light — top shelf","icon":"🌤️","detail":"Top shelf position works well in monsoon. Secure the small pot against wind gust tipping."},"npk":{"freq":"Every 6 weeks","icon":"🌱","detail":"Continue diluted balanced feed every 6 weeks during monsoon. Neem oil spray on foliage once monthly."},"spray":{"freq":"Mist once a week (AM)","icon":"💦","detail":"Reduce misting frequency as monsoon humidity compensates. Do not mist during active flowering periods."}},"winter":{"watering":{"freq":"Every 3–4 days","icon":"💧","detail":"Kamini does not go dormant — it may bloom in Pune's mild winter. Maintain regular but reduced watering every 3–4 days."},"pruning":{"freq":"Jan–Feb (light shaping)","icon":"✂️","detail":"Light shaping in January–February to prepare the miniature form for the spring blooming season."},"sunlight":{"freq":"Full winter sun — top shelf","icon":"🌞","detail":"Keep on the top shelf through all winter. Kamini often blooms through the cool season with fragrant white flower flushes."},"npk":{"freq":"Every 4 weeks","icon":"🌱","detail":"Continue regular balanced feeding in winter — Kamini remains active. Use balanced NPK 10-10-10 at quarter-strength."},"spray":{"freq":"Mist once a week (AM)","icon":"💦","detail":"Continue weekly morning misting in winter. Check for spider mites in warm dry December conditions."}}}},
  {"id":"p8","name":"Rubber Plant","botanical":"Ficus elastica","emoji":"🌿","color":"#8b4a6e","zone":"indoor","zone_label":"Indoors","pot_alert":False,"warn_msg":"","sick_msg":"","indoor_badge":True,"mini_badge":False,"pot_note":"35cm W × 50cm H — excellent depth; weight acts as anchor","ai_identified":False,"health_status":"unknown","health_notes":"","photo_before":"","photo_after":"","photo_before_url":"","photo_after_url":"","last_ai_analysis":None,"care":{"summer":{"watering":{"freq":"Every 7–10 days","icon":"💧💧","detail":"Strict drench-and-dry technique. Water deeply until runoff appears, then wait until top 2 full inches of soil are completely dry. Indoors in summer, AC may slow evaporation — always finger-test before watering."},"pruning":{"freq":"March (before flush)","icon":"✂️","detail":"Prune in March before the spring growth flush. Cut just above a leaf node — wear gloves as white latex sap irritates skin. Can cut back aggressively — Ficus rebounds with vigorous multi-branch regrowth."},"sunlight":{"freq":"Brightest indoor spot available","icon":"🌤️","detail":"Place at the sunniest indoor position — ideally near a large east or south-facing window. Rotate the pot 90° every 2 weeks to prevent one-sided lean."},"npk":{"freq":"Every 4 weeks","icon":"🌱","detail":"Nitrogen-dominant feed for strong glossy foliage: NPK 20-10-10. Organic: mustard cake liquid fertilizer (soak overnight, dilute 1:10)."},"spray":{"freq":"Wipe leaves every 2–3 weeks","icon":"🧽","detail":"Do NOT mist Ficus elastica — wet foliage causes leaf spot fungus. Wipe each large leaf individually with a damp soft cloth every 2–3 weeks."}},"monsoon":{"watering":{"freq":"Every 10–14 days","icon":"💧","detail":"Reduce further in monsoon even indoors — ambient humidity is higher overall. Top 3 inches must be fully dry before watering again."},"pruning":{"freq":"Avoid","icon":"🚫✂️","detail":"No pruning in monsoon even indoors. Latex cut wounds are slow to seal in humid conditions."},"sunlight":{"freq":"Brightest indoor spot — consistent","icon":"🌿","detail":"Keep in the same bright indoor spot throughout monsoon. Avoid moving the plant frequently — Ficus drops leaves in response to position changes."},"npk":{"freq":"Every 6 weeks (half-strength)","icon":"🌱","detail":"Continue light feeding every 6 weeks through monsoon — Ficus grows actively indoors year-round when given consistent light."},"spray":{"freq":"Wipe leaves monthly","icon":"🧽","detail":"Continue monthly leaf wiping indoors. Add a few drops of neem oil to the wiping cloth to prevent spider mites on the leaf undersides."}},"winter":{"watering":{"freq":"Every 2–3 weeks","icon":"💧","detail":"Ficus enters significant winter rest even indoors. Water very sparingly — once every 2–3 weeks. Top 3–4 inches must be fully dry. Overwatering in winter is the most common cause of indoor Ficus decline."},"pruning":{"freq":"Light shaping in Feb","icon":"✂️","detail":"Light directional shaping in February before spring growth flush. Remove leggy or crossing stems."},"sunlight":{"freq":"Best indoor light — near window","icon":"🌤️","detail":"Move as close to the largest window as possible in winter. Consider supplementing with a grow light (4 hours daily) in December–January."},"npk":{"freq":"Pause (Oct–Feb)","icon":"💤","detail":"Stop all fertilizing October through February. Resume in March with nitrogen-dominant feed (NPK 20-10-10)."},"spray":{"freq":"Wipe every 3 weeks","icon":"🧽","detail":"Continue dry-cloth leaf wiping every 3 weeks in winter."}}}},
  {"id":"p9","name":"Umbrella Plant","botanical":"Schefflera arboricola","emoji":"☂️","color":"#3a7d6e","zone":"indoor","zone_label":"Indoors","pot_alert":False,"warn_msg":"","sick_msg":"","indoor_badge":True,"mini_badge":False,"pot_note":"35cm W × 50cm H — excellent depth; low centre of gravity","ai_identified":False,"health_status":"unknown","health_notes":"","photo_before":"","photo_after":"","photo_before_url":"","photo_after_url":"","last_ai_analysis":None,"care":{"summer":{"watering":{"freq":"Every 7–10 days","icon":"💧💧","detail":"Let top 2 inches dry completely between waterings. Schefflera strongly dislikes wet feet — ensure pot has never-blocked drainage."},"pruning":{"freq":"March–April","icon":"✂️","detail":"Prune in early spring to control spread and encourage compact density. Very forgiving of hard pruning indoors — rebounds vigorously."},"sunlight":{"freq":"Brightest indirect indoor light","icon":"🌤️","detail":"Place near the largest window available. Rotate the pot 90° every 2 weeks to prevent uneven lean."},"npk":{"freq":"Every 4 weeks","icon":"🌱","detail":"Balanced NPK 10-10-10 monthly. Schefflera is a steady moderate feeder — consistent light doses outperform occasional heavy applications."},"spray":{"freq":"Mist twice a week (AM)","icon":"💦","detail":"Schefflera appreciates humidity. Mist the foliage lightly twice a week in the morning. Also deters spider mites — the most common indoor Schefflera pest."}},"monsoon":{"watering":{"freq":"Every 10–14 days","icon":"💧","detail":"Even indoors, overall ambient humidity is higher in monsoon. The deep 50cm pot retains moisture for longer. Touch-test soil deeply before every watering."},"pruning":{"freq":"Avoid (Jun–Sep)","icon":"🚫✂️","detail":"Skip pruning June through September indoors. Schefflera grows actively in monsoon humidity. Only remove dead or actively diseased stems."},"sunlight":{"freq":"Consistent bright indirect","icon":"🌿","detail":"Keep in the same indoor position throughout monsoon. Consider supplementing with a 4-hour daily grow light session."},"npk":{"freq":"Every 6 weeks","icon":"🌱","detail":"Continue light balanced NPK every 6 weeks during active growth. Working neem cake into the topsoil monthly helps manage fungus gnats."},"spray":{"freq":"Mist once a week (AM)","icon":"💦","detail":"Reduce to once-weekly misting as monsoon ambient humidity compensates. Do a monthly neem oil preventive spray on foliage."}},"winter":{"watering":{"freq":"Every 2–3 weeks","icon":"💧","detail":"Significantly reduce in winter. The deep 50cm pot retains moisture much longer in cool indoor conditions. Water only when top 3 inches are thoroughly dry."},"pruning":{"freq":"Late Feb (before flush)","icon":"✂️","detail":"Best structural pruning window is late February. Up to 30% of the canopy can be removed safely."},"sunlight":{"freq":"Best window position","icon":"🌤️","detail":"Move as close to the best available window as possible in winter. Consider supplementing with a grow light 4 hours daily in December–January."},"npk":{"freq":"Pause (Nov–Feb)","icon":"💤","detail":"Stop fertilizing November through February. Resume in March with balanced NPK as new growth initiates."},"spray":{"freq":"Mist once a week (AM)","icon":"💦","detail":"Continue once-weekly light misting in winter. Check undersides of leaves carefully for spider mite webbing."}}}},
  {"id":"p10","name":"Philodendron Xanadu","botanical":"Philodendron xanadu","emoji":"🌾","color":"#22c55e","zone":"shelf","zone_label":"Shelf Rack · West Balcony","pot_alert":False,"warn_msg":"","sick_msg":"🔴 RECOVERING: Remove ALL dead brown petiole debris from the crown immediately. Keep in bright shade on the shelf rack. Water every 2 days consistently. Do NOT fertilize until new healthy leaves push strongly.","indoor_badge":False,"mini_badge":False,"pot_note":"White dimpled round ceramic — small; upsize to 15cm once stable","ai_identified":False,"health_status":"warning","health_notes":"Recovering from stress — crown debris removal and consistent watering required.","photo_before":"","photo_after":"","photo_before_url":"","photo_after_url":"","last_ai_analysis":None,"care":{"summer":{"watering":{"freq":"Every 2 days","icon":"💧💧","detail":"Keep soil consistently moist. The plant is recovering — do not let it dry out. Check daily in summer; water when top 1 inch is dry. Small round pot dries fast."},"pruning":{"freq":"Remove dead debris only — urgent","icon":"🚨","detail":"URGENT FIRST ACTION: Remove every single brown dead petiole stump and fibrous debris from the base and crown. This is the #1 priority — the debris harbours rot and pests."},"sunlight":{"freq":"Bright shade — shield from direct west sun","icon":"🌿","detail":"Position on the shelf rack where it receives bright indirect light. The taller plants can shield it from the most intense 1–5 PM western blast."},"npk":{"freq":"None until recovery","icon":"⏸️","detail":"Do NOT fertilize until at least 2–3 healthy new leaves have fully emerged and hardened."},"spray":{"freq":"Mist lightly every 2 days (AM)","icon":"💦","detail":"Philodendron xanadu appreciates foliar humidity. Mist lightly every 2 days in the morning. Use plain room-temperature water."}},"monsoon":{"watering":{"freq":"Every 3–4 days","icon":"💧💧","detail":"Reduce as monsoon humidity compensates. Monsoon is actually a good recovery season for Philodendron. Ensure the small pot has excellent drainage."},"pruning":{"freq":"Remove dead leaves only","icon":"🍂","detail":"Continue removing dead leaves as they appear. Do not prune any green material — let the canopy rebuild naturally."},"sunlight":{"freq":"Bright shade — shelf rack","icon":"🌿","detail":"The shelf rack position in monsoon is ideal — protected from direct rain lash by the canopy above."},"npk":{"freq":"Monthly (half-strength) if recovered","icon":"🌱","detail":"If new healthy leaves have been appearing consistently for 4+ weeks, begin half-strength balanced NPK 10-10-10 monthly."},"spray":{"freq":"Mist twice a week (AM)","icon":"💦","detail":"Continue light misting twice a week in the morning. Wipe any sooty mold residue from leaves gently."}},"winter":{"watering":{"freq":"Every 4–5 days","icon":"💧","detail":"Reduce as growth slows. Keep soil lightly moist — never wet. Water in the morning only. By winter, if the plant has recovered, it will be looking much healthier."},"pruning":{"freq":"February — light clean-up","icon":"✂️","detail":"In February, do a clean-up of any remaining old or damaged leaves. By this point the plant should be pushing healthy lobed leaves regularly."},"sunlight":{"freq":"Mild winter sun OK — shelf rack","icon":"🌤️","detail":"The shelf rack in winter receives gentle morning sun which is highly beneficial for Philodendron."},"npk":{"freq":"Pause (Dec–Jan)","icon":"💤","detail":"Stop fertilizing December–January. Resume in February with half-strength balanced NPK."},"spray":{"freq":"Mist once a week (AM)","icon":"💦","detail":"Continue once-weekly morning misting to maintain leaf surface humidity in dry winter balcony air."}}}},
  {"id":"p11","name":"Boston Fern","botanical":"Nephrolepis exaltata","emoji":"🌿","color":"#16a34a","zone":"shelf","zone_label":"Shelf Rack · West Balcony","pot_alert":False,"warn_msg":"","sick_msg":"🔴 RECOVERING: Cut every single brown frond off at the base right now. Position on the shaded/lower part of the shelf rack. Mist heavily twice daily: morning and late evening. Keep the saucer with a little water.","indoor_badge":False,"mini_badge":False,"pot_note":"Amber/cream dimpled ceramic — larger pot — shade position critical","ai_identified":False,"health_status":"warning","health_notes":"Recovering — all brown fronds removed, twice-daily misting critical for recovery.","photo_before":"","photo_after":"","photo_before_url":"","photo_after_url":"","last_ai_analysis":None,"care":{"summer":{"watering":{"freq":"Daily — keep consistently moist","icon":"💧💧💧","detail":"Ferns must never dry out. Water daily in Pune summer heat. The soil should remain consistently moist at all times. EXCEPTION: allow a small amount of water to remain in the saucer."},"pruning":{"freq":"Remove all brown fronds — urgent","icon":"🚨","detail":"URGENT FIRST ACTION: Cut every single brown and crispy frond off at the base right now. The plant is spending energy trying to sustain dead fronds."},"sunlight":{"freq":"Full shade — lower/back of shelf","icon":"🌑","detail":"Position at the lowest or most rearward position on the shelf rack where it receives zero direct afternoon sun. Ferns need high humidity and complete shade."},"npk":{"freq":"None until recovery","icon":"⏸️","detail":"Do NOT fertilize until new fronds are pushing consistently for 3–4 weeks."},"spray":{"freq":"Mist heavily twice daily","icon":"💦💦💦","detail":"HUMIDITY IS EVERYTHING for fern recovery. Mist heavily in the morning AND again in the late evening. Consider placing a tray of wet pebbles near the pot."}},"monsoon":{"watering":{"freq":"Every 2 days — keep moist","icon":"💧💧","detail":"Monsoon is peak recovery and growth season for ferns. Water every 2 days. Allow a little water in the saucer. This is your best chance at a full fern recovery."},"pruning":{"freq":"Remove old fronds only","icon":"🍂","detail":"Continue removing any new brown or yellowing fronds promptly. Do not cut any green fronds."},"sunlight":{"freq":"Full shade — lower shelf","icon":"🌑","detail":"Keep at the lowest position on the shelf. The shelf rack's structure provides some protection from direct rain lash."},"npk":{"freq":"Monthly (half-strength) if recovered","icon":"🌱","detail":"Once the fern is pushing multiple healthy fronds consistently, begin half-strength balanced NPK monthly."},"spray":{"freq":"Mist daily (AM)","icon":"💦💦","detail":"Continue daily morning misting even in monsoon. The warm humid monsoon air is the closest thing to a fern's natural habitat."}},"winter":{"watering":{"freq":"Every 2–3 days","icon":"💧💧","detail":"Ferns do not go dormant but slow down. Keep soil consistently moist — never fully dry. Continue allowing a little water in the saucer."},"pruning":{"freq":"Remove old fronds monthly","icon":"🍂","detail":"Continue routine removal of any browning or yellowing fronds. A clean monthly tidy-up keeps the plant looking good."},"sunlight":{"freq":"Bright shade — lower shelf","icon":"🌑","detail":"The shelf rack in winter receives some gentle morning sun which is actually beneficial for a recovered fern."},"npk":{"freq":"Every 6 weeks (half-strength)","icon":"🌱","detail":"Continue light feeding every 6 weeks through winter if the plant is healthy. Ferns are light year-round feeders."},"spray":{"freq":"Mist daily (AM)","icon":"💦💦","detail":"Continue daily morning misting through winter — Pune's dry cool winter air is tough on ferns. If tips begin browning again, increase misting frequency."}}}},
  {"id":"p12","name":"Areca Palm","botanical":"Dypsis lutescens","emoji":"🌴","color":"#84cc16","zone":"shelf","zone_label":"Shelf Rack · West Balcony","pot_alert":False,"warn_msg":"","sick_msg":"🔴 RECOVERING: (1) Switch to filtered or overnight-rested tap water immediately — fluoride tip burn is the primary issue. (2) Cut all fully brown stems at the base. (3) Trim brown tips diagonally. (4) Elevate pot. (5) DO NOT repot until September–October.","indoor_badge":False,"mini_badge":False,"pot_note":"Yellow scalloped ceramic — needs upsize to 20cm+ by Sept","ai_identified":False,"health_status":"warning","health_notes":"Fluoride tip burn — switch to filtered water immediately. No repotting until post-monsoon.","photo_before":"","photo_after":"","photo_before_url":"","photo_after_url":"","last_ai_analysis":None,"care":{"summer":{"watering":{"freq":"Every 2–3 days — filtered water only","icon":"💧💧","detail":"CRITICAL: Switch to filtered water or leave tap water in an open container overnight before use — fluoride and chlorine off-gassing prevents tip burn."},"pruning":{"freq":"Remove brown stems & trim tips — urgent","icon":"🚨","detail":"URGENT: (1) Cut all fully brown dead stems off at the base. (2) Trim brown tips on surviving fronds diagonally following the natural leaf angle. Do NOT repot yet."},"sunlight":{"freq":"Bright indirect — shielded on shelf","icon":"🌿","detail":"Position on the shelf rack where it is partially shielded from the most intense western afternoon blast. Morning sun is acceptable and beneficial."},"npk":{"freq":"None until recovery","icon":"⏸️","detail":"Do NOT fertilize until the plant has pushed healthy new fronds for 4+ weeks and brown tipping is no longer advancing."},"spray":{"freq":"Mist every 2 days (AM)","icon":"💦","detail":"Areca Palm appreciates foliar humidity. Mist lightly every 2 days using filtered or overnight-rested water. Do NOT use unfiltered tap water for misting either."}},"monsoon":{"watering":{"freq":"Every 3–4 days — filtered water","icon":"💧💧","detail":"Continue using filtered or rested water — do not revert to direct tap water even in monsoon. Reduce frequency as monsoon rains supplement."},"pruning":{"freq":"Remove brown fronds as they appear","icon":"🍂","detail":"Continue removing fully brown stems promptly. New fronds pushing in monsoon should have clean green tips if the fluoride issue was addressed."},"sunlight":{"freq":"Bright indirect — shelf rack","icon":"🌿","detail":"Position on the shelf where it gets bright indirect light. Bright diffused monsoon light is well-suited to Areca."},"npk":{"freq":"Monthly (if recovered)","icon":"🌱","detail":"If healthy new fronds are appearing without brown tips, begin monthly balanced NPK 10-10-10 plus Epsom salt solution monthly."},"spray":{"freq":"Mist every 2–3 days (AM)","icon":"💦","detail":"Continue misting every 2–3 days using filtered or rested water. Monsoon warm humidity helps but the shelf position may remain drier than open air."}},"winter":{"watering":{"freq":"Every 4–5 days — filtered water","icon":"💧","detail":"Reduce frequency in winter. Continue using filtered or overnight-rested water always — fluoride sensitivity is permanent, not just a recovery-phase concern."},"pruning":{"freq":"Feb (repot + divide)","icon":"✂️✂️","detail":"IMPORTANT: In February–March, plan the repot that was deferred from summer. Move to minimum 20cm width pot. Separate some stems into a second pot."},"sunlight":{"freq":"Bright indirect — shelf rack","icon":"🌿","detail":"Shelf rack in winter gives gentle morning sun which is beneficial. Areca's bronze tip damage should be significantly reduced by winter if the water change was made."},"npk":{"freq":"Every 6 weeks","icon":"🌱","detail":"Continue feeding every 6 weeks through winter. Balanced NPK 10-10-10 plus Epsom salt monthly."},"spray":{"freq":"Mist every 2–3 days (AM)","icon":"💦","detail":"Continue misting with filtered water 2–3 times a week through winter. Monitor new frond tips closely."}}}},
]

# ── SESSION STATE INIT ────────────────────────────────────────────────────────
def init_session():
    defaults = {
        "season": "summer",
        "care_cat": "watering",
        "view": "grid",
        "show_add": False,
        "editing_id": None,
        "add_step": 1,
        "ai_result": None,
        "pending_zone": "frontline",
        "pending_pot_note": "",
        "pending_mini": False,
        "pending_indoor": False,
        "plants_seeded": False,
        "settings_loaded": False,
        "ai_advice_cache": {},
        "photo_update_id": None,
        "gemini_api_key": "",
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

init_session()

# ── DATABASE INIT + SEED ──────────────────────────────────────────────────────
@st.cache_resource
def do_init_db():
    init_db()
    return True

do_init_db()

def seed_defaults_if_empty():
    if st.session_state.plants_seeded:
        return
    try:
        plants = load_all_plants()
        if len(plants) == 0:
            for p in DEFAULT_PLANTS:
                p2 = dict(p)
                p2["care"] = json.dumps(p2["care"])
                upsert_plant(p2)
        st.session_state.plants_seeded = True
    except Exception:
        pass

seed_defaults_if_empty()

def load_settings_once():
    if st.session_state.settings_loaded:
        return
    try:
        s = load_settings()
        if "season" in s:    st.session_state.season    = s["season"]
        if "care_cat" in s:  st.session_state.care_cat  = s["care_cat"]
        if "view" in s:      st.session_state.view       = s["view"]
        st.session_state.settings_loaded = True
    except Exception:
        st.session_state.settings_loaded = True

load_settings_once()

# ── HELPERS ───────────────────────────────────────────────────────────────────
def get_care(plant: dict, season: str, cat: str) -> dict:
    care = plant.get("care", {})
    if isinstance(care, str):
        try:    care = json.loads(care)
        except: care = {}
    return care.get(season, {}).get(cat, {"freq": "—", "icon": "—", "detail": "No data."})

def get_all_plants() -> list:
    try:    return load_all_plants()
    except: return []

def health_badge_html(status: str) -> str:
    if status == "healthy":
        return f'<span class="badge" style="background:rgba(125,168,123,0.2);border-color:{G};color:#90e890">✓ HEALTHY</span>'
    elif status == "warning":
        return f'<span class="badge badge-warn">⚠ WARNING</span>'
    elif status == "critical":
        return f'<span class="badge badge-sick">🔴 CRITICAL</span>'
    return ""

def photo_img_html(url: str, b64: str, label: str, color: str) -> str:
    src = url if url else (f"data:image/jpeg;base64,{b64}" if b64 else "")
    if src:
        return f'<div class="photo-slot"><img src="{src}" alt="{label}"><div class="photo-lbl">{label}</div></div>'
    return f'<div class="photo-slot"><div class="photo-icon">📷</div><div class="photo-lbl">{label}</div></div>'

# ── SIDEBAR ───────────────────────────────────────────────────────────────────
def render_sidebar(plants: list):
    with st.sidebar:
        st.markdown(f"""
        <div class="sp">
          <div class="sp-n">🌿 Pune Balcony</div>
          <div class="sp-m">
            West-facing High-rise<br>
            {len(plants)} varieties · 5 zones<br>
            Gemini AI · Supabase
          </div>
        </div>""", unsafe_allow_html=True)

        # API key fallback
        has_key = False
        try:    _ = st.secrets["GEMINI_API_KEY"]; has_key = True
        except: pass
        if not has_key:
            st.markdown(f'<div class="ctrl-label">Gemini API Key</div>', unsafe_allow_html=True)
            k = st.text_input("key", type="password", placeholder="AIzaSy...", label_visibility="collapsed")
            if k: st.session_state.gemini_api_key = k
        else:
            st.markdown(f'<div style="font-size:10px;color:{G};padding:2px 0 6px;font-family:\'JetBrains Mono\',monospace">🔑 API key active</div>', unsafe_allow_html=True)

        st.markdown("---")

        # Season
        st.markdown('<div class="ctrl-label">Season</div>', unsafe_allow_html=True)
        season_opts = {"🌞 Summer (Mar–May)": "summer", "🌧️ Monsoon (Jun–Oct)": "monsoon", "❄️ Winter (Nov–Feb)": "winter"}
        for lbl, val in season_opts.items():
            active = st.session_state.season == val
            sc, _ = SEASON_COLORS[val]
            style = f"border-color:{sc}!important;color:{sc}!important;background:rgba({','.join(str(int(sc.lstrip('#')[i:i+2],16)) for i in (0,2,4))},0.12)!important;" if active else ""
            if st.button(lbl, key=f"s_{val}", use_container_width=True):
                st.session_state.season = val
                try: save_setting("season", val)
                except: pass
                st.rerun()

        st.markdown("---")

        # Care category
        st.markdown('<div class="ctrl-label">Care Focus</div>', unsafe_allow_html=True)
        for cat in CATS:
            lbl = f"{CAT_ICONS[cat]} {CAT_LABELS[cat]}"
            active = st.session_state.care_cat == cat
            if st.button(lbl, key=f"c_{cat}", use_container_width=True):
                st.session_state.care_cat = cat
                try: save_setting("care_cat", cat)
                except: pass
                st.rerun()

        st.markdown("---")

        # View toggle
        st.markdown('<div class="ctrl-label">View</div>', unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        if c1.button("⊞ Grid",  key="vg", use_container_width=True): st.session_state.view = "grid";  st.rerun()
        if c2.button("≡ List",  key="vt", use_container_width=True): st.session_state.view = "table"; st.rerun()

        st.markdown("---")

        # Add plant
        if st.button("＋ Add / Identify Plant", type="primary", use_container_width=True):
            st.session_state.show_add  = True
            st.session_state.add_step  = 1
            st.session_state.ai_result = None
            st.rerun()

        st.markdown("---")

        # Sick plants quick list
        sick = [p for p in plants if p.get("sick_msg") or p.get("health_status") in ("warning", "critical")]
        if sick:
            st.markdown(f'<div class="ctrl-label" style="color:{R}">⚠ Needs Attention</div>', unsafe_allow_html=True)
            for p in sick:
                st.markdown(f'<div style="font-family:\'JetBrains Mono\',monospace;font-size:10px;color:{R};padding:3px 0">{p["emoji"]} {p["name"]}</div>', unsafe_allow_html=True)

# ── SITE HEADER ───────────────────────────────────────────────────────────────
def render_header(plants: list):
    zones_count = len(set(p["zone"] for p in plants))
    st.markdown(f"""
    <div class="site-header">
      <div>
        <div class="header-eyebrow">Pune · Maharashtra · West-facing High-rise</div>
        <div class="header-h1">Balcony <em>Plant Care</em></div>
      </div>
      <div class="header-stats">
        <div class="stat"><div class="stat-num">{len(plants)}</div><div class="stat-lbl">Varieties</div></div>
        <div class="stat"><div class="stat-num">{zones_count}</div><div class="stat-lbl">Zones</div></div>
        <div class="stat"><div class="stat-num">3</div><div class="stat-lbl">Seasons</div></div>
      </div>
    </div>
    """, unsafe_allow_html=True)

# ── PLANT CARD HTML ───────────────────────────────────────────────────────────
def plant_card_html(p: dict, season: str, cat: str) -> str:
    d    = get_care(p, season, cat)
    cc, cb = CAT_COLORS[cat]
    zm   = ZONE_META.get(p.get("zone", "frontline"), ZONE_META["frontline"])
    col  = p.get("color", G)

    badges = "".join([
        '<span class="badge badge-repot">REPOT</span>'   if p.get("pot_alert")    else "",
        '<span class="badge badge-warn">⚠️ RISK</span>'  if p.get("warn_msg")     else "",
        '<span class="badge badge-sick">🔴 SICK</span>'  if p.get("sick_msg")     else "",
        '<span class="badge badge-indoor">INDOORS</span>'if p.get("indoor_badge") else "",
        '<span class="badge badge-mini">MINI</span>'     if p.get("mini_badge")   else "",
        '<span class="badge badge-ai">AI ID</span>'      if p.get("ai_identified")else "",
        health_badge_html(p.get("health_status", "unknown")),
    ])

    warn = f'<div class="alert-warn">{p["warn_msg"]}</div>' if p.get("warn_msg") else ""
    sick = f'<div class="alert-sick">{p["sick_msg"]}</div>' if p.get("sick_msg") else ""

    photo_b = photo_img_html(p.get("photo_before_url",""), p.get("photo_before",""), "BEFORE", col)
    photo_a = photo_img_html(p.get("photo_after_url",""),  p.get("photo_after",""),  "AFTER",  col)

    return f"""
<div class="plant-card" style="border-color:{col}30" id="card-{p['id']}">
  <div class="card-accent" style="background:linear-gradient(90deg,{col},{col}00)"></div>
  <div class="card-header">
    <div class="card-emoji" style="background:{col}18;border-color:{col}33">{p.get('emoji','🌿')}</div>
    <div style="flex:1;min-width:0">
      <div class="card-name">{p['name']}</div>
      <div class="card-bot">{p.get('botanical','')}</div>
      <div class="card-zone" style="color:{zm['color']}">{p.get('zone_label', zm['label'])}</div>
      <div class="badges">{badges}</div>
    </div>
  </div>
  {warn}{sick}
  <div class="photo-strip">{photo_b}{photo_a}</div>
  <div class="care-freq" style="background:{cb};border-color:{cc}55;color:{cc}">
    <span>{d.get('icon','')}</span><span>{d.get('freq','—')}</span>
  </div>
  <div class="care-detail">{d.get('detail','No data available.')}</div>
</div>"""

# ── GRID VIEW ─────────────────────────────────────────────────────────────────
def render_grid(plants: list):
    season = st.session_state.season
    cat    = st.session_state.care_cat
    cc, _  = CAT_COLORS[cat]

    # Season + care indicator
    sc, scb = SEASON_COLORS[season]
    season_label = {"summer":"🌞 Summer","monsoon":"🌧️ Monsoon","winter":"❄️ Winter"}[season]
    cat_label    = f"{CAT_ICONS[cat]} {CAT_LABELS[cat]}"
    st.markdown(f"""
    <div style="padding:10px 24px 0;display:flex;gap:8px;align-items:center">
      <span style="font-family:'JetBrains Mono',monospace;font-size:10px;padding:4px 12px;border-radius:20px;background:{scb};border:1px solid {sc}55;color:{sc}">{season_label}</span>
      <span style="font-family:'JetBrains Mono',monospace;font-size:10px;padding:4px 12px;border-radius:20px;background:{CAT_COLORS[cat][1]};border:1px solid {cc}55;color:{cc}">{cat_label}</span>
    </div>
    """, unsafe_allow_html=True)

    st.markdown('<div class="main-content">', unsafe_allow_html=True)

    for zone_key in ZONE_ORDER:
        zm    = ZONE_META[zone_key]
        group = [p for p in plants if p.get("zone") == zone_key]
        if not group:
            continue

        names = " · ".join(f"{p['emoji']} {p['name'].split()[0]}" for p in group)
        st.markdown(f"""
        <div class="zone-section">
          <div class="zone-header" style="background:rgba({','.join(str(int(zm['color'].lstrip('#')[i:i+2],16)) for i in (0,2,4))},0.07);border-color:{zm['color']}33">
            <span style="font-size:15px">{zm['icon']}</span>
            <span class="zone-name" style="color:{zm['color']}">{zm['label']}</span>
            <span class="zone-list">{names}</span>
          </div>
        """, unsafe_allow_html=True)

        cols = st.columns(min(len(group), 3))
        for i, plant in enumerate(group):
            with cols[i % 3]:
                st.markdown(plant_card_html(plant, season, cat), unsafe_allow_html=True)
                c1, c2, c3 = st.columns(3)
                if c1.button("📷 Photo", key=f"ph_{plant['id']}", use_container_width=True):
                    st.session_state.photo_update_id = plant["id"]
                    st.rerun()
                if c2.button("✎ Edit", key=f"ed_{plant['id']}", use_container_width=True):
                    st.session_state.editing_id = plant["id"]
                    st.rerun()
                if c3.button("🤖 AI Care", key=f"ai_{plant['id']}", use_container_width=True):
                    with st.spinner("Asking Gemini..."):
                        try:
                            advice = get_ai_care_advice(plant, season, cat)
                            st.session_state.ai_advice_cache[plant["id"]] = advice
                        except Exception as ex:
                            st.error(f"AI error: {ex}")
                if plant["id"] in st.session_state.ai_advice_cache:
                    st.markdown(f"""
                    <div class="ai-card">
                      <div class="ai-card-title">🤖 Gemini · {season} {cat}</div>
                      <div class="ai-card-body">{st.session_state.ai_advice_cache[plant['id']]}</div>
                    </div>""", unsafe_allow_html=True)

        st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('</div>', unsafe_allow_html=True)

# ── TABLE VIEW ────────────────────────────────────────────────────────────────
def render_table(plants: list):
    season = st.session_state.season
    cat    = st.session_state.care_cat
    cc, cb = CAT_COLORS[cat]

    st.markdown('<div class="main-content">', unsafe_allow_html=True)
    rows_html = ""
    for p in plants:
        d  = get_care(p, season, cat)
        zm = ZONE_META.get(p.get("zone","frontline"), ZONE_META["frontline"])
        col = p.get("color", G)
        sick_badge = '<span class="badge badge-sick" style="margin-top:3px;display:inline-block">🔴 SICK</span>' if p.get("sick_msg") else ""
        rows_html += f"""
        <tr>
          <td style="border-left-color:{col}">
            <span style="font-size:18px">{p.get('emoji','🌿')}</span>
            &nbsp;
            <span class="tbl-name">{p['name']}</span><br>
            <span class="tbl-bot">{p.get('botanical','')}</span><br>
            <span style="font-family:'JetBrains Mono',monospace;font-size:9px;color:{zm['color']}">{p.get('zone_label','')}</span>
            {sick_badge}
          </td>
          <td style="vertical-align:middle;text-align:center">
            <span class="tbl-freq" style="background:{cb};border-color:{cc}55;color:{cc}">{d.get('icon','')} {d.get('freq','—')}</span>
          </td>
          <td>{d.get('detail','—')}</td>
        </tr>"""

    st.markdown(f"""
    <div style="overflow-x:auto">
    <table class="tbl">
      <thead><tr>
        <th style="width:200px">Plant</th>
        <th style="width:150px">Frequency</th>
        <th>Care Protocol</th>
      </tr></thead>
      <tbody>{rows_html}</tbody>
    </table>
    </div>""", unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

# ── LEGEND ────────────────────────────────────────────────────────────────────
def render_legend(plants: list):
    descs = {
        "frontline": "Max heat · Full western sun · Gale winds",
        "backwall":  "Protected shade · No direct afternoon sun",
        "shelf":     "Shelf rack · All heights · West balcony",
        "indoor":    "Bright indoor light · Controlled conditions",
    }
    items_html = ""
    for zk in ZONE_ORDER:
        zm    = ZONE_META[zk]
        plist = " · ".join(p["name"] for p in plants if p.get("zone") == zk)
        col   = zm["color"]
        r,g,b = int(col[1:3],16),int(col[3:5],16),int(col[5:7],16)
        items_html += f"""
        <div class="legend-item" style="background:rgba({r},{g},{b},0.06);border-color:rgba({r},{g},{b},0.2)">
          <div class="legend-zone" style="color:{col}">{zm['icon']} {zm['label']}</div>
          <div class="legend-plants">{plist or '—'}</div>
          <div class="legend-desc">{descs[zk]}</div>
        </div>"""

    st.markdown(f"""
    <div style="padding:0 24px">
      <div class="legend">
        <div class="legend-title">Zone Reference</div>
        <div class="legend-grid">{items_html}</div>
      </div>
    </div>""", unsafe_allow_html=True)

# ── ADD / IDENTIFY PLANT MODAL ────────────────────────────────────────────────
def render_add_modal():
    st.markdown("---")
    st.markdown(f'<div class="sec-label">＋ Add / Identify New Plant</div>', unsafe_allow_html=True)

    step = st.session_state.add_step

    # STEP 1: Upload photo
    if step == 1:
        st.markdown(f'<div style="font-family:\'JetBrains Mono\',monospace;font-size:11px;color:{T2};margin-bottom:8px">Step 1 of 3 · Upload a photo of your plant</div>', unsafe_allow_html=True)
        uploaded = st.file_uploader("Plant photo", type=["jpg","jpeg","png","webp"], key="add_upload")
        c1, c2 = st.columns([1,4])
        if c1.button("Cancel", key="add_cancel"):
            st.session_state.show_add = False
            st.rerun()
        if uploaded and c2.button("Identify with Gemini AI →", type="primary", key="add_identify"):
            if not get_gemini_key():
                st.error("Add Gemini API key in sidebar first.")
            else:
                with st.spinner("🤖 Gemini is identifying your plant..."):
                    try:
                        img_bytes = compress_image(uploaded)
                        result    = identify_plant(img_bytes)
                        st.session_state.ai_result       = result
                        st.session_state._pending_bytes  = img_bytes
                        st.session_state.add_step        = 2
                        st.rerun()
                    except Exception as ex:
                        st.error(f"Identification failed: {ex}")

    # STEP 2: Confirm + placement questions
    elif step == 2:
        r = st.session_state.ai_result
        if not r:
            st.session_state.add_step = 1; st.rerun()

        conf_color = {
            "high": G, "medium": A, "low": R
        }.get(r.get("confidence","low"), T2)

        st.markdown(f"""
        <div class="ai-card">
          <div class="ai-card-title">🤖 Gemini Identified</div>
          <div style="font-size:16px;font-weight:500;color:{T1};margin-bottom:4px">{r.get('emoji','🌿')} {r.get('name','Unknown Plant')}</div>
          <div style="font-size:11px;color:{T3};font-style:italic;margin-bottom:6px">{r.get('botanical','')}</div>
          <div style="font-family:'JetBrains Mono',monospace;font-size:10px;color:{conf_color};margin-bottom:8px">Confidence: {r.get('confidence','—').upper()}</div>
          <div class="ai-card-body">{r.get('notes','')}</div>
        </div>""", unsafe_allow_html=True)

        st.markdown(f'<div style="font-family:\'JetBrains Mono\',monospace;font-size:11px;color:{T2};margin:12px 0 8px">Step 2 of 3 · Confirm details & placement</div>', unsafe_allow_html=True)

        col1, col2 = st.columns(2)
        with col1:
            name      = st.text_input("Plant name",     value=r.get("name",""), key="add_name")
            botanical = st.text_input("Botanical name", value=r.get("botanical",""), key="add_bot")
            emoji_in  = st.text_input("Emoji",          value=r.get("emoji","🌿"), key="add_emoji", max_chars=4)
        with col2:
            zone_disp = {v["label"]: k for k, v in ZONE_META.items()}
            zone_lbl  = st.selectbox("Zone / Position", list(zone_disp.keys()), key="add_zone_sel")
            zone_key  = zone_disp[zone_lbl]
            pot_note  = st.text_input("Pot / container notes", key="add_pot")
            is_mini   = st.checkbox("Mini / Bonsai", key="add_mini")
            is_indoor = st.checkbox("Indoors", key="add_indoor")

        warn_msg = st.text_area("Position warning (optional)", height=60, key="add_warn")
        sick_msg = st.text_area("Health / recovery note (optional)", height=60, key="add_sick")

        c1, c2, c3 = st.columns([1,1,2])
        if c1.button("← Back", key="add_back2"):
            st.session_state.add_step = 1; st.rerun()
        if c2.button("Cancel", key="add_cancel2"):
            st.session_state.show_add = False; st.rerun()
        if c3.button("Save Plant →", type="primary", key="add_save"):
            try:
                import uuid, re
                plant_id   = "p_" + re.sub(r"[^a-z0-9]","", name.lower())[:12] + "_" + str(uuid.uuid4())[:6]
                img_bytes  = st.session_state.get("_pending_bytes", b"")
                before_url = ""
                before_b64 = ""
                if img_bytes:
                    path = f"{plant_id}/before.jpg"
                    try:
                        before_url = upload_photo_to_storage(img_bytes, path)
                    except Exception:
                        before_b64 = image_to_base64(img_bytes)

                new_plant = {
                    "id":             plant_id,
                    "name":           name or r.get("name","Unknown"),
                    "botanical":      botanical or r.get("botanical",""),
                    "emoji":          emoji_in  or r.get("emoji","🌿"),
                    "color":          r.get("color", G),
                    "zone":           zone_key,
                    "zone_label":     ZONE_META[zone_key]["label"],
                    "pot_note":       pot_note,
                    "pot_alert":      False,
                    "mini_badge":     is_mini,
                    "indoor_badge":   is_indoor,
                    "warn_msg":       warn_msg,
                    "sick_msg":       sick_msg,
                    "care":           json.dumps(r.get("care", {})),
                    "photo_before":   before_b64,
                    "photo_after":    "",
                    "photo_before_url": before_url,
                    "photo_after_url":  "",
                    "ai_identified":  True,
                    "health_status":  "unknown",
                    "health_notes":   "",
                    "last_ai_analysis": datetime.datetime.now(),
                }
                upsert_plant(new_plant)
                log_action(plant_id, "identified", f"AI identified as {name}", season=st.session_state.season)
                st.session_state.show_add  = False
                st.session_state.ai_result = None
                st.session_state.add_step  = 1
                st.success(f"✓ {name} added!")
                st.rerun()
            except Exception as ex:
                st.error(f"Save failed: {ex}")

# ── UPDATE PHOTO MODAL ────────────────────────────────────────────────────────
def render_photo_modal(plant_id: str, plants: list):
    plant = next((p for p in plants if p["id"] == plant_id), None)
    if not plant:
        st.session_state.photo_update_id = None; return

    st.markdown("---")
    st.markdown(f'<div class="sec-label">📷 Update Photo · {plant["emoji"]} {plant["name"]}</div>', unsafe_allow_html=True)

    slot = st.radio("Photo slot", ["Before (baseline)", "After / Progress"], key="photo_slot_radio", horizontal=True)
    slot_key = "before" if "Before" in slot else "after"

    uploaded = st.file_uploader("Upload photo", type=["jpg","jpeg","png","webp"], key=f"photo_up_{plant_id}")
    run_health = st.checkbox("🤖 Run Gemini health analysis on this photo", value=True, key="run_health_cb")

    c1, c2 = st.columns([1,3])
    if c1.button("Cancel", key="photo_cancel"):
        st.session_state.photo_update_id = None; st.rerun()

    if uploaded and c2.button("Save Photo →", type="primary", key="photo_save"):
        with st.spinner("Processing..."):
            try:
                img_bytes = compress_image(uploaded)
                path      = f"{plant_id}/{slot_key}.jpg"
                pub_url   = upload_photo_to_storage(img_bytes, path)
                b64       = image_to_base64(img_bytes) if not pub_url else ""

                update = dict(plant)
                update["care"] = json.dumps(update.get("care", {})) if isinstance(update.get("care"), dict) else update.get("care","{}") 
                if slot_key == "before":
                    update["photo_before"]     = b64
                    update["photo_before_url"] = pub_url
                else:
                    update["photo_after"]     = b64
                    update["photo_after_url"] = pub_url

                if run_health and get_gemini_key():
                    with st.spinner("🤖 Analysing plant health..."):
                        health = analyse_health(img_bytes)
                        update["health_status"]    = health.get("health_status", "unknown")
                        update["health_notes"]     = health.get("updated_care_notes", "")
                        update["last_ai_analysis"] = datetime.datetime.now()
                        if health.get("sick_msg"):
                            update["sick_msg"] = health["sick_msg"]

                        score = health.get("health_score", 0)
                        obs   = health.get("observations", [])
                        acts  = health.get("immediate_actions", [])
                        st.markdown(f"""
                        <div class="ai-card">
                          <div class="ai-card-title">🤖 Health Analysis</div>
                          <div style="font-family:'JetBrains Mono',monospace;font-size:11px;margin-bottom:6px">
                            Status: <span style="color:{'#7da87b' if health.get('health_status')=='healthy' else A if health.get('health_status')=='warning' else R}">{health.get('health_status','—').upper()}</span>
                            &nbsp;·&nbsp; Score: {score}/100
                          </div>
                          {''.join(f'<div style="font-size:11px;color:{T2};margin-bottom:3px">• {o}</div>' for o in obs[:3])}
                          {'<div style="font-size:11px;font-weight:500;color:'+A+';margin-top:6px">Immediate actions:</div>' if acts else ''}
                          {''.join(f'<div style="font-size:11px;color:{T2};margin-bottom:3px">→ {a}</div>' for a in acts[:3])}
                        </div>""", unsafe_allow_html=True)

                upsert_plant(update)
                log_action(plant_id, f"photo_{slot_key}", "Photo updated + health analysis" if run_health else "Photo updated", season=st.session_state.season)
                st.success("✓ Photo saved!")
                st.session_state.photo_update_id = None
                st.rerun()
            except Exception as ex:
                st.error(f"Failed: {ex}")

# ── EDIT PLANT MODAL ──────────────────────────────────────────────────────────
def render_edit_modal(plant_id: str, plants: list):
    plant = next((p for p in plants if p["id"] == plant_id), None)
    if not plant:
        st.session_state.editing_id = None; return

    care = plant.get("care", {})
    if isinstance(care, str):
        try:    care = json.loads(care)
        except: care = {}

    st.markdown("---")
    st.markdown(f'<div class="sec-label">✎ Edit Plant · {plant["emoji"]} {plant["name"]}</div>', unsafe_allow_html=True)

    tab_identity, tab_status, tab_care = st.tabs(["Identity", "Status & Alerts", "Care Protocol"])

    with tab_identity:
        c1, c2 = st.columns([3,1])
        name      = c1.text_input("Common name",    value=plant.get("name",""), key=f"e_name_{plant_id}")
        emoji_in  = c2.text_input("Emoji",          value=plant.get("emoji","🌿"), key=f"e_emoji_{plant_id}", max_chars=4)
        botanical = st.text_input("Botanical name", value=plant.get("botanical",""), key=f"e_bot_{plant_id}")
        color     = st.color_picker("Accent colour", value=plant.get("color","#7da87b"), key=f"e_color_{plant_id}")
        zone_disp = {v["label"]: k for k, v in ZONE_META.items()}
        curr_zone_lbl = ZONE_META.get(plant.get("zone","frontline"), ZONE_META["frontline"])["label"]
        zone_lbl  = st.selectbox("Zone", list(zone_disp.keys()), index=list(zone_disp.keys()).index(curr_zone_lbl), key=f"e_zone_{plant_id}")
        pot_note  = st.text_input("Pot / container notes", value=plant.get("pot_note",""), key=f"e_pot_{plant_id}")

    with tab_status:
        pot_alert  = st.checkbox("Needs repotting",       value=bool(plant.get("pot_alert")),   key=f"e_repot_{plant_id}")
        mini_badge = st.checkbox("Mini / Bonsai",         value=bool(plant.get("mini_badge")),  key=f"e_mini_{plant_id}")
        indoor_b   = st.checkbox("Indoors",               value=bool(plant.get("indoor_badge")),key=f"e_indoor_{plant_id}")
        warn_msg   = st.text_area("⚠️ Position warning",  value=plant.get("warn_msg",""), height=80, key=f"e_warn_{plant_id}")
        sick_msg   = st.text_area("🔴 Health / recovery", value=plant.get("sick_msg",""), height=80, key=f"e_sick_{plant_id}")
        hlth_opts  = ["unknown","healthy","warning","critical"]
        hlth_idx   = hlth_opts.index(plant.get("health_status","unknown")) if plant.get("health_status") in hlth_opts else 0
        health_st  = st.selectbox("Health status", hlth_opts, index=hlth_idx, key=f"e_health_{plant_id}")
        health_notes = st.text_area("Health notes", value=plant.get("health_notes",""), height=60, key=f"e_hnotes_{plant_id}")

    with tab_care:
        st.caption("Edit care instructions per season and category.")
        new_care = {}
        for s in SEASONS:
            st.markdown(f"**{'🌞 Summer' if s=='summer' else '🌧️ Monsoon' if s=='monsoon' else '❄️ Winter'}**")
            new_care[s] = {}
            for c in CATS:
                existing = care.get(s, {}).get(c, {"freq":"","icon":"","detail":""})
                with st.expander(f"{CAT_ICONS[c]} {CAT_LABELS[c]}"):
                    freq   = st.text_input("Frequency",          value=existing.get("freq",""),   key=f"e_{s}_{c}_freq_{plant_id}")
                    icon   = st.text_input("Icon (emoji)",        value=existing.get("icon",""),   key=f"e_{s}_{c}_icon_{plant_id}", max_chars=20)
                    detail = st.text_area( "Detail instructions", value=existing.get("detail",""), height=100, key=f"e_{s}_{c}_det_{plant_id}")
                    new_care[s][c] = {"freq": freq, "icon": icon, "detail": detail}

    c1, c2, c3 = st.columns([1,1,2])
    if c1.button("Cancel", key=f"e_cancel_{plant_id}"):
        st.session_state.editing_id = None; st.rerun()
    if c2.button("🗑️ Delete", key=f"e_delete_{plant_id}"):
        delete_plant(plant_id)
        st.session_state.editing_id = None
        st.success("Plant deleted.")
        st.rerun()
    if c3.button("✓ Save Changes", type="primary", key=f"e_save_{plant_id}"):
        updated = dict(plant)
        updated.update({
            "name":          name,
            "botanical":     botanical,
            "emoji":         emoji_in,
            "color":         color,
            "zone":          zone_disp[zone_lbl],
            "zone_label":    zone_lbl,
            "pot_note":      pot_note,
            "pot_alert":     pot_alert,
            "mini_badge":    mini_badge,
            "indoor_badge":  indoor_b,
            "warn_msg":      warn_msg,
            "sick_msg":      sick_msg,
            "health_status": health_st,
            "health_notes":  health_notes,
            "care":          json.dumps(new_care),
        })
        upsert_plant(updated)
        log_action(plant_id, "edited", "Manual edit", season=st.session_state.season)
        st.session_state.editing_id = None
        st.success("✓ Changes saved!")
        st.rerun()

# ── FOOTER ────────────────────────────────────────────────────────────────────
def render_footer():
    st.markdown("""
    <div class="footer">
      PUNE BALCONY CARE SYSTEM · WEST + SOUTH WALL · POWERED BY GEMINI AI · SUPABASE STORAGE
    </div>""", unsafe_allow_html=True)

# ── MAIN ──────────────────────────────────────────────────────────────────────
def main():
    plants = get_all_plants()

    render_sidebar(plants)
    render_header(plants)

    # Active modals take priority
    if st.session_state.show_add:
        render_add_modal()
    elif st.session_state.photo_update_id:
        render_photo_modal(st.session_state.photo_update_id, plants)
    elif st.session_state.editing_id:
        render_edit_modal(st.session_state.editing_id, plants)
    else:
        if st.session_state.view == "grid":
            render_grid(plants)
        else:
            render_table(plants)
        render_legend(plants)

    render_footer()

if __name__ == "__main__":
    main()