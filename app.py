import hmac, html, os, sqlite3
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import streamlit as st
from dotenv import load_dotenv
load_dotenv()

st.set_page_config(page_title="Boîte à suggestions · ACE COP'MONDE", page_icon="⭐", layout="centered")

DB_PATH = os.environ.get("DB_PATH", "suggestions.db")
PER_PAGE = 5
TZ = ZoneInfo("Africa/Douala")
MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]

try:
    ADMIN_PWD = st.secrets.get("ADMIN_PASSWORD") or os.environ.get("ADMIN_PASSWORD")
except Exception:
    ADMIN_PWD = os.environ.get("ADMIN_PASSWORD")

st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:wght@600;800&family=Source+Sans+3:wght@400;600&display=swap');
.stApp { background:#f3f6fb; }
html, body, [class*="css"] { font-family:'Source Sans 3',sans-serif; color:#1b2440; }
h1, h2, h3 { font-family:'Bricolage Grotesque',sans-serif !important; color:#0f1b3d; letter-spacing:-.01em; }
.welcome { background:#0f1b3d; color:#fff; border-radius:16px; padding:20px 22px; border-left:6px solid #f2b705; margin:10px 0 22px; line-height:1.6; }
.welcome b { color:#f2b705; }
.card { background:#fff; border:1px solid #dfe5f1; border-radius:14px; padding:14px 16px; margin-top:14px; }
.meta { color:#6b7794; font-size:.85rem; margin-bottom:6px; }
.reply { background:#fff7d6; border-left:4px solid #f2b705; border-radius:8px; padding:10px 12px; margin-top:12px; }
</style>""", unsafe_allow_html=True)


def db():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    con.execute("""CREATE TABLE IF NOT EXISTS suggestions(
        id INTEGER PRIMARY KEY AUTOINCREMENT, message TEXT NOT NULL, created_at TEXT NOT NULL,
        reply TEXT, replied_at TEXT)""")
    return con


def now():
    return datetime.now(timezone.utc).replace(tzinfo=None).isoformat(timespec="seconds")


def fmt(iso):
    d = datetime.fromisoformat(iso).replace(tzinfo=timezone.utc).astimezone(TZ)
    return f"{d.day} {MOIS[d.month - 1]} {d.year} à {d:%H:%M}"


def esc(text):
    return html.escape(text).replace("\n", "<br>")


# ---------- En-tête ----------
c1, c2 = st.columns([1, 6], vertical_alignment="center")
c1.image("logo.png", width=70)
c2.markdown("# Boîte à suggestions")
st.markdown(
    """<div class="welcome"><b>Chers Accompagnateurs, votre voix compte.</b><br>
Une remarque, une idée, une difficulté que vous n'avez pas pu partager officiellement ? Déposez-la ici,
en toute liberté : <b>aucun nom, aucune adresse, aucune trace</b>. Chaque message est lu, et l’équipe du
diocèse y répond. Ensemble, faisons grandir le mouvement avec espérance.</div>""",
    unsafe_allow_html=True,
)

# ---------- Admin ----------
if "is_admin" not in st.session_state:
    st.session_state.is_admin = False
with st.sidebar:
    st.subheader("Espace administrateur")
    if st.session_state.is_admin:
        st.success("Connecté : vous pouvez répondre.")
        if st.button("Se déconnecter"):
            st.session_state.is_admin = False
            st.rerun()
    else:
        pwd = st.text_input("Mot de passe", type="password")
        if st.button("Se connecter"):
            if ADMIN_PWD and hmac.compare_digest(pwd, ADMIN_PWD):
                st.session_state.is_admin = True
                st.rerun()
            else:
                st.error("Mot de passe incorrect." if ADMIN_PWD else "Aucun mot de passe configuré.")

# ---------- Nouvelle suggestion ----------
with st.form("new", clear_on_submit=True):
    msg = st.text_area("Votre suggestion", max_chars=1000, height=150,
                       placeholder="Écrivez ici votre remarque ou votre proposition…")
    sent = st.form_submit_button("Envoyer anonymement", type="primary")
if sent:
    if len(msg.strip()) < 10:
        st.warning("Votre message est un peu court : merci de donner quelques détails (10 caractères minimum).")
    else:
        with db() as con:
            con.execute("INSERT INTO suggestions(message, created_at) VALUES (?, ?)", (msg.strip(), now()))
        st.session_state.page = 1
        st.success("Merci ! Votre suggestion a bien été envoyée, de façon anonyme.")

# ---------- Liste paginée (plus récentes d'abord) ----------
st.markdown("## Suggestions des Accs")
with db() as con:
    total = con.execute("SELECT COUNT(*) FROM suggestions").fetchone()[0]
    pages = max(1, -(-total // PER_PAGE))
    page = min(max(1, st.session_state.get("page", 1)), pages)
    st.session_state.page = page
    rows = con.execute("SELECT * FROM suggestions ORDER BY id DESC LIMIT ? OFFSET ?",
                       (PER_PAGE, (page - 1) * PER_PAGE)).fetchall()

if not rows:
    st.info("Aucune suggestion pour le moment. Soyez le premier à partager une idée !")

for r in rows:
    reply = (f'<div class="reply"><b>Réponse de l’équipe</b> · <span class="meta">{fmt(r["replied_at"])}</span>'
             f'<br>{esc(r["reply"])}</div>') if r["reply"] else ""
    st.markdown(f'<div class="card"><div class="meta">Suggestion anonyme · {fmt(r["created_at"])}</div>'
                f'{esc(r["message"])}{reply}</div>', unsafe_allow_html=True)
    if st.session_state.is_admin:
        with st.form(f"reply_{r['id']}"):
            text = st.text_area("Votre réponse", value=r["reply"] or "", key=f"t{r['id']}", height=90)
            a, b = st.columns(2)
            ok = a.form_submit_button("Répondre" if not r["reply"] else "Modifier la réponse")
            rm = b.form_submit_button("Supprimer")
        if ok and text.strip():
            with db() as con:
                con.execute("UPDATE suggestions SET reply=?, replied_at=? WHERE id=?", (text.strip(), now(), r["id"]))
            st.rerun()
        if rm:
            with db() as con:
                con.execute("DELETE FROM suggestions WHERE id=?", (r["id"],))
            st.rerun()

if pages > 1:
    p1, p2, p3 = st.columns([1, 2, 1], vertical_alignment="center")
    p1.button("← Précédent", disabled=page <= 1, on_click=lambda: st.session_state.update(page=page - 1))
    p2.markdown(f"<p style='text-align:center;margin:0'>Page {page} / {pages}</p>", unsafe_allow_html=True)
    p3.button("Suivant →", disabled=page >= pages, on_click=lambda: st.session_state.update(page=page + 1))

