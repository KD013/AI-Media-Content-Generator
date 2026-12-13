import os
import hmac
import hashlib
import secrets
import sqlite3
from datetime import datetime

import streamlit as st
from openai import OpenAI

# ---------------------------------------------------------
# Page setup
# ---------------------------------------------------------
st.set_page_config(
    page_title="CreatorAI | Digital Media Studio",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="expanded",
)

DB_PATH = os.getenv("DATABASE_PATH", "creatorai.db")
MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")


# ---------------------------------------------------------
# Database and authentication
# ---------------------------------------------------------
def get_db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                salt TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                topic TEXT NOT NULL,
                content_type TEXT NOT NULL,
                tone TEXT NOT NULL,
                language TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        """)


def password_digest(password, salt):
    return hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), 260000
    ).hex()


def create_user(name, email, password):
    salt = secrets.token_hex(16)
    digest = password_digest(password, salt)
    try:
        with get_db() as conn:
            conn.execute(
                "INSERT INTO users (name, email, password_hash, salt, created_at) VALUES (?, ?, ?, ?, ?)",
                (name.strip(), email.strip().lower(), digest, salt, datetime.now().isoformat(timespec="seconds")),
            )
        return True, "Account created. Please sign in."
    except sqlite3.IntegrityError:
        return False, "An account with this email already exists."


def authenticate(email, password):
    with get_db() as conn:
        user = conn.execute(
            "SELECT * FROM users WHERE email = ?", (email.strip().lower(),)
        ).fetchone()
    if not user:
        return None
    candidate = password_digest(password, user["salt"])
    if hmac.compare_digest(candidate, user["password_hash"]):
        return {"id": user["id"], "name": user["name"], "email": user["email"]}
    return None


def save_history(user_id, topic, content_type, tone, language, content):
    with get_db() as conn:
        conn.execute(
            """INSERT INTO history
            (user_id, topic, content_type, tone, language, content, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (user_id, topic, content_type, tone, language, content, datetime.now().isoformat(timespec="seconds")),
        )


def load_history(user_id, limit=50):
    with get_db() as conn:
        return conn.execute(
            "SELECT * FROM history WHERE user_id = ? ORDER BY id DESC LIMIT ?",
            (user_id, limit),
        ).fetchall()


init_db()


# ---------------------------------------------------------
# Visual design
# ---------------------------------------------------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');
:root { --ink:#172033; --muted:#68738a; --violet:#6657e8; --line:#e8eaf2; }
html, body, [class*="css"] { font-family:'DM Sans',sans-serif; }
.stApp { background:linear-gradient(135deg,#f7f8ff 0%,#f8faff 48%,#f4f7fc 100%); color:var(--ink); }
.block-container { max-width:1240px; padding-top:2rem; padding-bottom:3rem; }
h1,h2,h3 { font-family:'Manrope',sans-serif !important; letter-spacing:-.035em; color:#172033; }
.hero { padding:30px 34px; border-radius:24px; color:white; background:linear-gradient(120deg,#29265f 0%,#5546c8 55%,#8273f2 100%); box-shadow:0 16px 38px rgba(65,57,160,.18); margin-bottom:24px; }
.hero h1 { color:white !important; font-size:2.1rem; margin:0 0 8px 0; }
.hero p { color:#e8e6ff; margin:0; font-size:1rem; }
.eyebrow { text-transform:uppercase; letter-spacing:.15em; font-size:.72rem; font-weight:700; color:#c9c5ff; margin-bottom:10px; }
.panel { background:white; border:1px solid var(--line); border-radius:20px; padding:24px; box-shadow:0 8px 26px rgba(34,45,80,.045); }
.metric { background:white; border:1px solid var(--line); border-radius:17px; padding:18px 20px; }
.metric-label { color:#758099; font-size:.82rem; font-weight:600; }
.metric-value { color:#202943; font-family:'Manrope',sans-serif; font-size:1.7rem; font-weight:800; margin-top:4px; }
div.stButton > button, div.stFormSubmitButton > button { border-radius:11px; min-height:44px; font-weight:700; }
div.stButton > button[kind="primary"], div.stFormSubmitButton > button[kind="primary"] { background:#6657e8; border-color:#6657e8; }
[data-testid="stSidebar"] { background:#fff; border-right:1px solid #eceef5; }
[data-testid="stSidebar"] .block-container { padding-top:2rem; }
div[data-baseweb="input"] input, div[data-baseweb="textarea"] textarea { border-radius:10px; }
.small-muted { color:#758099; font-size:.86rem; }
div[data-testid="stAlert"] { border-radius:12px; }
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------
# Session state
# ---------------------------------------------------------
for key, default in {
    "user": None,
    "generated_content": "",
    "active_page": "Dashboard",
    "auth_mode": "Sign in",
}.items():
    if key not in st.session_state:
        st.session_state[key] = default


# ---------------------------------------------------------
# Authentication screen
# ---------------------------------------------------------
def auth_screen():
    left, right = st.columns([1.05, 1], gap="large")
    with left:
        st.markdown("""
        <div class="hero" style="min-height:420px;display:flex;flex-direction:column;justify-content:center;">
          <div class="eyebrow">YOUR CREATIVE WORKSPACE</div>
          <h1 style="font-size:2.6rem;">Ideas into content.<br>In a few clicks.</h1>
          <p>Create blogs, social posts, summaries and ad copy with an AI-powered writing studio.</p>
          <div style="margin-top:38px;font-size:2.4rem;">✦　✍　◈</div>
          <p style="margin-top:12px;font-size:.86rem;">Plan · Create · Save · Share</p>
        </div>
        """, unsafe_allow_html=True)
    with right:
        st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)
        st.markdown("<h2>Welcome to CreatorAI</h2><p class='small-muted'>Sign in to continue to your digital media studio.</p>", unsafe_allow_html=True)
        mode = st.radio("Choose an option", ["Sign in", "Create account"], horizontal=True, label_visibility="collapsed")
        st.session_state.auth_mode = mode

        if mode == "Create account":
            with st.form("signup_form", clear_on_submit=False):
                name = st.text_input("Full name", placeholder="Your name")
                email = st.text_input("Email address", placeholder="you@example.com")
                password = st.text_input("Create password", type="password", help="Use at least 8 characters.")
                confirm = st.text_input("Confirm password", type="password")
                submitted = st.form_submit_button("Create account", type="primary", use_container_width=True)
            if submitted:
                if not name.strip() or not email.strip() or not password:
                    st.error("Please complete all fields.")
                elif "@" not in email or "." not in email.split("@")[-1]:
                    st.error("Please enter a valid email address.")
                elif len(password) < 8:
                    st.error("Password must contain at least 8 characters.")
                elif password != confirm:
                    st.error("Passwords do not match.")
                else:
                    ok, message = create_user(name, email, password)
                    (st.success if ok else st.error)(message)
                    if ok:
                        st.session_state.auth_mode = "Sign in"
                        st.rerun()
        else:
            with st.form("signin_form"):
                email = st.text_input("Email address", placeholder="you@example.com")
                password = st.text_input("Password", type="password")
                submitted = st.form_submit_button("Sign in", type="primary", use_container_width=True)
            if submitted:
                user = authenticate(email, password)
                if user:
                    st.session_state.user = user
                    st.session_state.active_page = "Dashboard"
                    st.rerun()
                else:
                    st.error("Email or password is incorrect.")

        st.markdown("<p class='small-muted' style='margin-top:22px;'>Your account is stored in this application's database. Keep your password private.</p>", unsafe_allow_html=True)


# ---------------------------------------------------------
# AI generation
# ---------------------------------------------------------
def generate_content(topic, content_type, tone, language, audience, keywords, word_limit):
    api_key = st.secrets.get("OPENAI_API_KEY", os.getenv("OPENAI_API_KEY", ""))
    if not api_key:
        raise ValueError("The OpenAI API key is not configured. Add OPENAI_API_KEY in Streamlit Secrets.")
    client = OpenAI(api_key=api_key)
    prompt = f"""
You are an expert digital content creator. Create polished, original content using these details:
Topic: {topic}
Content type: {content_type}
Tone: {tone}
Language: {language}
Target audience: {audience}
Keywords to include naturally: {keywords or "None provided"}
Approximate word limit: {word_limit}

Requirements:
- Match the selected content type and audience.
- Use the requested language and tone.
- Make the writing clear, engaging, useful and well-structured.
- Include a suitable title when appropriate.
- Avoid keyword stuffing, repetition and fabricated facts.
- Return only the finished content.
"""
    response = client.responses.create(model=MODEL, input=prompt)
    return response.output_text


# ---------------------------------------------------------
# Main application
# ---------------------------------------------------------
if st.session_state.user is None:
    auth_screen()
    st.stop()

user = st.session_state.user

with st.sidebar:
    st.markdown("<div style='font-family:Manrope;font-size:1.45rem;font-weight:800;color:#29265f;'>✦ CreatorAI</div><div class='small-muted'>Digital Media Studio</div>", unsafe_allow_html=True)
    st.divider()
    st.markdown(f"**Hello, {user['name']}**")
    page = st.radio("WORKSPACE", ["Dashboard", "Create Content", "My History"], label_visibility="visible")
    st.session_state.active_page = page
    st.divider()
    st.markdown("<div class='small-muted'>YOUR ACCOUNT</div>", unsafe_allow_html=True)
    st.caption(user["email"])
    if st.button("Log out", use_container_width=True):
        st.session_state.user = None
        st.session_state.generated_content = ""
        st.rerun()
    st.markdown("<div class='small-muted' style='margin-top:28px;'>AI-Based Digital Media Content Generator</div>", unsafe_allow_html=True)


if page == "Dashboard":
    st.markdown(f"""
    <div class="hero">
      <div class="eyebrow">CREATOR DASHBOARD</div>
      <h1>Good to see you, {user['name'].split()[0]}.</h1>
      <p>Your next great piece of content starts with an idea. What will you create today?</p>
    </div>
    """, unsafe_allow_html=True)
    records = load_history(user["id"])
    total = len(records)
    blogs = sum(1 for item in records if item["content_type"] == "Blog")
    social = sum(1 for item in records if item["content_type"] == "Social Media Caption")
    c1, c2, c3 = st.columns(3)
    for col, label, value in [
        (c1, "CONTENT CREATED", total),
        (c2, "BLOGS GENERATED", blogs),
        (c3, "SOCIAL CAPTIONS", social),
    ]:
        with col:
            st.markdown(f"<div class='metric'><div class='metric-label'>{label}</div><div class='metric-value'>{value}</div></div>", unsafe_allow_html=True)
    st.write("")
    st.markdown("### Your creative toolkit")
    cards = st.columns(4)
    for col, emoji, title, desc in [
        (cards[0], "✍️", "Blog writing", "Create informative articles."),
        (cards[1], "📱", "Social captions", "Write engaging social posts."),
        (cards[2], "📄", "Summaries", "Make long ideas concise."),
        (cards[3], "📣", "Advertisements", "Craft persuasive ad copy."),
    ]:
        with col:
            st.markdown(f"<div class='panel' style='height:165px;'><div style='font-size:1.7rem'>{emoji}</div><b>{title}</b><p class='small-muted'>{desc}</p></div>", unsafe_allow_html=True)
    st.write("")
    if st.button("＋ Create new content", type="primary"):
        st.session_state.active_page = "Create Content"
        st.rerun()
    st.markdown("### Recent activity")
    if records:
        for item in records[:5]:
            with st.container(border=True):
                st.markdown(f"**{item['topic']}**")
                st.caption(f"{item['content_type']} · {item['created_at'][:16].replace('T', ' ')}")
    else:
        st.info("No content yet. Open Create Content to make your first piece.")


elif page == "Create Content":
    st.markdown("<div class='hero'><div class='eyebrow'>AI WRITING STUDIO</div><h1>Create something brilliant.</h1><p>Describe your idea, choose your style and let CreatorAI help you shape it.</p></div>", unsafe_allow_html=True)
    left, right = st.columns([1, 1], gap="large")
    with left:
        st.markdown("<div class='panel'>", unsafe_allow_html=True)
        st.markdown("### Content brief")
        with st.form("content_form"):
            topic = st.text_input("What is your topic?", placeholder="e.g. Benefits of Artificial Intelligence")
            content_type = st.selectbox("Content format", ["Blog", "Social Media Caption", "Summary", "Advertisement"])
            tone = st.selectbox("Writing tone", ["Professional", "Informative", "Friendly", "Creative", "Persuasive"])
            language = st.selectbox("Language", ["English", "Hindi", "Hinglish"])
            audience = st.text_input("Target audience", placeholder="e.g. College students, business owners")
            keywords = st.text_input("Keywords (optional)", placeholder="e.g. technology, AI, learning")
            word_limit = st.slider("Approximate word count", 50, 1000, 200, 50)
            submitted = st.form_submit_button("✦ Generate content", type="primary", use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)
        if submitted:
            if not topic.strip():
                st.warning("Please enter a topic first.")
            else:
                try:
                    with st.spinner("Creating your content..."):
                        result = generate_content(topic, content_type, tone, language, audience or "General audience", keywords, word_limit)
                    st.session_state.generated_content = result
                    save_history(user["id"], topic.strip(), content_type, tone, language, result)
                    st.success("Your content is ready!")
                except ValueError as exc:
                    st.error(str(exc))
                except Exception as exc:
                    st.error("Generation failed. Check your API key, billing and internet connection.")
                    st.caption(str(exc))
    with right:
        st.markdown("<div class='panel'>", unsafe_allow_html=True)
        st.markdown("### Your generated content")
        if st.session_state.generated_content:
            st.markdown(st.session_state.generated_content)
            st.download_button("⬇ Download as TXT", st.session_state.generated_content, file_name="creatorai_content.txt", mime="text/plain", use_container_width=True)
        else:
            st.markdown("<div style='padding:70px 12px;text-align:center;color:#8790a5;'><div style='font-size:2.5rem;'>✧</div><b>Your content will appear here</b><p class='small-muted'>Complete the brief and click Generate content.</p></div>", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)


elif page == "My History":
    st.markdown("<div class='hero'><div class='eyebrow'>YOUR LIBRARY</div><h1>My content history</h1><p>Revisit the ideas and content you have created.</p></div>", unsafe_allow_html=True)
    records = load_history(user["id"])
    if not records:
        st.info("Your history is empty. Generate content to see it here.")
    else:
        for item in records:
            with st.expander(f"{item['topic']}  ·  {item['content_type']}  ·  {item['created_at'][:16].replace('T', ' ')}"):
                st.write(item["content"])
                st.download_button("Download this content", item["content"], file_name=f"creatorai_{item['id']}.txt", mime="text/plain", key=f"download_{item['id']}")


st.divider()
st.caption("CreatorAI · AI-Based Digital Media Content Generator · Academic Capstone Project")
st.caption("Please review AI-generated content for accuracy before publishing.")
