"""
🎙️  VOICE ATTENDANCE  —  Streamlit app
Call out a roll number and/or a student's name; present students are auto-marked
and everyone else is auto-detected as absent.
"""

from __future__ import annotations

import hashlib
import io
from datetime import datetime
from pathlib import Path

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

from core.match import match_transcript
from core.transcribe import TranscriptionError, transcribe_audio

load_dotenv()

DATA_FILE = Path(__file__).parent / "data" / "students.csv"

st.set_page_config(
    page_title="Voice Attendance",
    page_icon="🎙️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --------------------------------------------------------------------------- #
# Futuristic UI — injected CSS (glassmorphism + neon glow + Orbitron font)
# --------------------------------------------------------------------------- #
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@500;700;900&family=Rajdhani:wght@400;500;600;700&display=swap');

    :root {
        --neon-cyan: #00f0ff;
        --neon-magenta: #ff2bd6;
        --neon-green: #25ff9a;
        --bg-0: #05060f;
        --bg-1: #0b0f24;
    }

    .stApp {
        background:
            radial-gradient(1200px 600px at 10% -10%, rgba(0,240,255,0.10), transparent 60%),
            radial-gradient(1000px 500px at 110% 10%, rgba(255,43,214,0.10), transparent 55%),
            linear-gradient(160deg, var(--bg-0) 0%, var(--bg-1) 100%);
        color: #e9f1ff;
        font-family: 'Rajdhani', sans-serif;
    }

    /* Hero header */
    .hero {
        text-align: center;
        padding: 1.6rem 1rem 1.2rem;
        margin-bottom: 0.5rem;
        border-radius: 22px;
        background: rgba(10, 16, 40, 0.45);
        border: 1px solid rgba(0, 240, 255, 0.25);
        box-shadow: 0 0 40px rgba(0,240,255,0.12), inset 0 0 40px rgba(255,43,214,0.05);
        backdrop-filter: blur(8px);
    }
    .hero h1 {
        font-family: 'Orbitron', sans-serif;
        font-weight: 900;
        font-size: 2.5rem;
        letter-spacing: 4px;
        margin: 0;
        background: linear-gradient(90deg, var(--neon-cyan), var(--neon-magenta));
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        text-shadow: 0 0 24px rgba(0,240,255,0.35);
        animation: flicker 4s infinite alternate;
    }
    .hero p {
        font-size: 1.05rem;
        letter-spacing: 2px;
        color: #9fb6d8;
        margin: 0.4rem 0 0;
        text-transform: uppercase;
    }
    @keyframes flicker {
        0%, 100% { opacity: 1; }
        92% { opacity: 1; }
        94% { opacity: 0.78; }
        96% { opacity: 1; }
    }

    /* Stat cards */
    .stat-grid { display: flex; gap: 1rem; margin: 0.6rem 0 1.2rem; }
    .stat {
        flex: 1;
        border-radius: 18px;
        padding: 1.1rem 1.2rem;
        background: rgba(12, 20, 48, 0.55);
        border: 1px solid rgba(255,255,255,0.08);
        backdrop-filter: blur(6px);
        position: relative;
        overflow: hidden;
    }
    .stat .label { font-size: 0.8rem; letter-spacing: 2px; color: #8fa6c9; text-transform: uppercase; }
    .stat .value { font-family: 'Orbitron'; font-size: 2.4rem; font-weight: 700; line-height: 1.1; }
    .stat.total .value { color: #cfe3ff; text-shadow: 0 0 18px rgba(207,227,255,0.4); }
    .stat.present .value { color: var(--neon-green); text-shadow: 0 0 18px rgba(37,255,154,0.5); }
    .stat.absent .value { color: var(--neon-magenta); text-shadow: 0 0 18px rgba(255,43,214,0.5); }
    .stat::after {
        content: ''; position: absolute; left: 0; bottom: 0; height: 3px; width: 100%;
        background: linear-gradient(90deg, var(--neon-cyan), var(--neon-magenta));
        opacity: 0.7;
    }

    /* Roster pills */
    .pill-row { display: flex; flex-wrap: wrap; gap: 0.5rem; margin-top: 0.4rem; }
    .pill {
        padding: 0.35rem 0.8rem; border-radius: 999px; font-weight: 600;
        font-size: 0.92rem; letter-spacing: 0.5px; border: 1px solid transparent;
    }
    .pill.present {
        color: var(--neon-green);
        background: rgba(37,255,154,0.08);
        border-color: rgba(37,255,154,0.4);
        box-shadow: 0 0 12px rgba(37,255,154,0.25);
    }
    .pill.absent {
        color: #ff7ae0;
        background: rgba(255,43,214,0.07);
        border-color: rgba(255,43,214,0.35);
    }

    h2, h3, .stMarkdown h2, .stMarkdown h3 {
        font-family: 'Orbitron', sans-serif !important;
        letter-spacing: 1.5px;
        color: #d7e6ff;
    }

    /* Buttons */
    .stButton > button {
        font-family: 'Rajdhani'; font-weight: 700; letter-spacing: 1px;
        border-radius: 12px;
        border: 1px solid rgba(0,240,255,0.45);
        background: rgba(0,240,255,0.08);
        color: var(--neon-cyan);
        transition: all 0.18s ease;
    }
    .stButton > button:hover {
        background: rgba(0,240,255,0.18);
        box-shadow: 0 0 18px rgba(0,240,255,0.45);
        color: #ffffff;
    }

    section[data-testid="stSidebar"] {
        background: rgba(7, 10, 26, 0.85);
        border-right: 1px solid rgba(0,240,255,0.18);
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# --------------------------------------------------------------------------- #
# State
# --------------------------------------------------------------------------- #
def _load_roster() -> pd.DataFrame:
    if DATA_FILE.exists():
        df = pd.read_csv(DATA_FILE)
    else:
        df = pd.DataFrame(columns=["roll_no", "name"])
    df["roll_no"] = pd.to_numeric(df["roll_no"], errors="coerce").astype("Int64")
    return df.dropna(subset=["roll_no"]).reset_index(drop=True)


if "roster" not in st.session_state:
    st.session_state.roster = _load_roster()
if "present" not in st.session_state:
    st.session_state.present = set()
if "transcripts" not in st.session_state:
    st.session_state.transcripts = []
if "last_audio" not in st.session_state:
    st.session_state.last_audio = None

roster: pd.DataFrame = st.session_state.roster


# --------------------------------------------------------------------------- #
# Sidebar — roster + settings
# --------------------------------------------------------------------------- #
with st.sidebar:
    st.header("⚙  Control Deck")

    import os

    key = os.getenv("HF_TOKEN", "").strip()
    if key and key != "hf_your_token_here":
        st.success("Hugging Face token loaded from .env", icon="🔑")
    else:
        st.error("No token — add HF_TOKEN to .env", icon="🔑")

    st.divider()
    st.subheader("Class roster")

    uploaded = st.file_uploader("Upload roster CSV (roll_no, name)", type=["csv"])
    if uploaded is not None:
        try:
            new_df = pd.read_csv(uploaded)
            new_df.columns = [c.strip().lower() for c in new_df.columns]
            new_df = new_df[["roll_no", "name"]]
            new_df["roll_no"] = pd.to_numeric(new_df["roll_no"], errors="coerce").astype("Int64")
            st.session_state.roster = new_df.dropna(subset=["roll_no"]).reset_index(drop=True)
            st.session_state.present = set()
            st.success(f"Loaded {len(st.session_state.roster)} students.")
            st.rerun()
        except Exception as exc:  # noqa: BLE001
            st.error(f"Couldn't read that CSV: {exc}")

    with st.form("add_student", clear_on_submit=True):
        st.caption("Add a student")
        c1, c2 = st.columns([1, 2])
        new_roll = c1.number_input("Roll", min_value=1, step=1, value=len(roster) + 1)
        new_name = c2.text_input("Name")
        if st.form_submit_button("➕ Add"):
            if new_name.strip():
                st.session_state.roster = pd.concat(
                    [roster, pd.DataFrame([{"roll_no": int(new_roll), "name": new_name.strip()}])],
                    ignore_index=True,
                )
                st.rerun()

    st.divider()
    st.subheader("Detection")
    threshold = st.slider(
        "Name match sensitivity", 60, 95, 82,
        help="Lower = more lenient name matching (catches mispronunciations, but more false positives).",
    )

    st.divider()
    if st.button("♻  Reset attendance", use_container_width=True):
        st.session_state.present = set()
        st.session_state.transcripts = []
        st.session_state.last_audio = None
        st.rerun()


# --------------------------------------------------------------------------- #
# Header
# --------------------------------------------------------------------------- #
st.markdown(
    """
    <div class="hero">
        <h1>VOICE ATTENDANCE</h1>
        <p>Call the roll · names &amp; numbers auto-detected · absentees auto-filled</p>
    </div>
    """,
    unsafe_allow_html=True,
)

if roster.empty:
    st.warning("Your roster is empty. Add students or upload a CSV from the sidebar.")
    st.stop()

total = len(roster)
present_set: set = st.session_state.present
all_rolls = set(int(r) for r in roster["roll_no"].tolist())
present_set &= all_rolls  # drop any stale rolls
absent_set = all_rolls - present_set


# --------------------------------------------------------------------------- #
# Stat cards
# --------------------------------------------------------------------------- #
st.markdown(
    f"""
    <div class="stat-grid">
        <div class="stat total"><div class="label">Total</div><div class="value">{total}</div></div>
        <div class="stat present"><div class="label">Present</div><div class="value">{len(present_set)}</div></div>
        <div class="stat absent"><div class="label">Absent</div><div class="value">{len(absent_set)}</div></div>
    </div>
    """,
    unsafe_allow_html=True,
)


# --------------------------------------------------------------------------- #
# Voice capture
# --------------------------------------------------------------------------- #
left, right = st.columns([1, 1], gap="large")

with left:
    st.subheader("🎙  Call the roll")
    st.caption("Tap to record, say e.g. *“Roll number three, Rohan Gupta”*, then stop.")
    audio = st.audio_input("Record roll-call", label_visibility="collapsed")

    if audio is not None:
        audio_bytes = audio.getvalue()
        digest = hashlib.md5(audio_bytes).hexdigest()
        if digest != st.session_state.last_audio:
            st.session_state.last_audio = digest
            with st.spinner("Transcribing & detecting students…"):
                try:
                    text = transcribe_audio(audio_bytes)
                except TranscriptionError as exc:
                    st.error(str(exc))
                    text = ""

            if text:
                st.session_state.transcripts.append(text)
                result = match_transcript(
                    text,
                    list(zip(roster["roll_no"], roster["name"])),
                    name_threshold=threshold,
                )
                newly = result.present_rolls - st.session_state.present
                st.session_state.present |= result.present_rolls
                if newly:
                    names = ", ".join(
                        roster.loc[roster["roll_no"] == r, "name"].iloc[0] for r in sorted(newly)
                    )
                    st.success(f"Marked present: {names}")
                else:
                    st.info("No new students detected in that clip.")
                st.rerun()

    if st.session_state.transcripts:
        with st.expander("🗒  Transcript log", expanded=True):
            for i, t in enumerate(reversed(st.session_state.transcripts), 1):
                st.markdown(f"`{len(st.session_state.transcripts) - i + 1}` — {t}")

with right:
    st.subheader("📋  Live status")

    def _pills(rolls: set, css_class: str) -> str:
        items = roster[roster["roll_no"].isin(rolls)].sort_values("roll_no")
        pills = "".join(
            f'<span class="pill {css_class}">{int(r.roll_no)} · {r.name}</span>'
            for r in items.itertuples()
        )
        return f'<div class="pill-row">{pills or "<span style=\'color:#6b7a99\'>— none —</span>"}</div>'

    st.markdown("**✅ Present**", unsafe_allow_html=True)
    st.markdown(_pills(present_set, "present"), unsafe_allow_html=True)
    st.markdown("<br>**🚫 Absent**", unsafe_allow_html=True)
    st.markdown(_pills(absent_set, "absent"), unsafe_allow_html=True)


# --------------------------------------------------------------------------- #
# Editable register (manual override) + export
# --------------------------------------------------------------------------- #
st.divider()
st.subheader("🗂  Attendance register")
st.caption("Auto-filled from voice. Tick / untick to override manually.")

register = roster.sort_values("roll_no").copy()
register["Present"] = register["roll_no"].apply(lambda r: int(r) in present_set)
register = register.rename(columns={"roll_no": "Roll", "name": "Name"})

edited = st.data_editor(
    register[["Roll", "Name", "Present"]],
    hide_index=True,
    use_container_width=True,
    disabled=["Roll", "Name"],
    column_config={
        "Present": st.column_config.CheckboxColumn("Present", help="Manual override"),
    },
    key="register_editor",
)

# Reconcile manual edits back into the present set.
new_present = {int(row.Roll) for row in edited.itertuples() if row.Present}
if new_present != present_set:
    st.session_state.present = new_present
    st.rerun()

# Export
export_df = edited.copy()
export_df["Status"] = export_df["Present"].map({True: "Present", False: "Absent"})
export_df["Date"] = datetime.now().strftime("%Y-%m-%d")
csv_buf = io.StringIO()
export_df[["Date", "Roll", "Name", "Status"]].to_csv(csv_buf, index=False)

st.download_button(
    "⬇  Download attendance CSV",
    data=csv_buf.getvalue(),
    file_name=f"attendance_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
    mime="text/csv",
    use_container_width=True,
)
