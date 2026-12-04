import json
import re
import urllib.parse
import urllib.request
from dotenv import load_dotenv
from duckduckgo_search import DDGS
from groq import Groq
import streamlit as st
from youtube_transcript_api import YouTubeTranscriptApi

load_dotenv()
client = Groq()

st.set_page_config(page_title="Jenny AI - Advanced Study Suite", layout="wide")

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700&display=swap');
    html, body, [class*="css"], .stMarkdown, .stButton, input, textarea {
        font-family: 'Plus+Jakarta+Sans', -apple-system, BlinkMacSystemFont, sans-serif !important;
    }
    @keyframes slideUp {
        from { opacity: 0; transform: translateY(14px); }
        to { opacity: 1; transform: translateY(0); }
    }
    .stApp {
        background-color: #0b0f19;
        color: #f3f4f6;
    }
    .skeo-card {
        background: linear-gradient(145deg, #131b2e, #0f1626);
        border: 1px solid rgba(255, 255, 255, 0.06);
        border-radius: 16px;
        padding: 24px;
        box-shadow: 0 12px 40px rgba(0, 0, 0, 0.5), inset 0 1px 0 rgba(255, 255, 255, 0.08);
        margin-bottom: 20px;
        animation: slideUp 0.4s cubic-bezier(0.16, 1, 0.3, 1);
    }
    .stButton>button {
        width: 100%;
        background: linear-gradient(145deg, #4f46e5, #4338ca);
        color: #ffffff;
        border-radius: 12px;
        border: none;
        padding: 0.65rem 1.2rem;
        font-weight: 600;
        letter-spacing: -0.01em;
        box-shadow: 0 6px 20px rgba(79, 70, 229, 0.4), inset 0 1px 0 rgba(255, 255, 255, 0.2);
        transition: all 0.25s ease;
    }
    .stButton>button:hover {
        transform: translateY(-2px);
        box-shadow: 0 10px 28px rgba(79, 70, 229, 0.6), inset 0 1px 0 rgba(255, 255, 255, 0.3);
        background: linear-gradient(145deg, #6366f1, #4f46e5);
    }
    .stButton>button:active {
        transform: translateY(1px);
        box-shadow: 0 2px 10px rgba(79, 70, 229, 0.3), inset 0 2px 4px rgba(0, 0, 0, 0.2);
    }
    section[data-testid="stSidebar"] {
        background-color: #0d1322 !important;
        border-right: 1px solid rgba(255, 255, 255, 0.05);
    }
    [data-testid="stChatMessage"] {
        background: linear-gradient(145deg, #131b2e, #101728) !important;
        border: 1px solid rgba(255, 255, 255, 0.05);
        border-radius: 14px;
        padding: 18px;
        margin-bottom: 14px;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.3), inset 0 1px 0 rgba(255, 255, 255, 0.04);
        animation: slideUp 0.35s ease-out;
        transition: transform 0.2s ease, border-color 0.2s ease;
    }
    [data-testid="stChatMessage"]:hover {
        border-color: rgba(99, 102, 241, 0.3);
        transform: translateX(4px);
    }
    div[role="radiogroup"] label {
        background: rgba(255, 255, 255, 0.02) !important;
        border: 1px solid rgba(255, 255, 255, 0.06) !important;
        border-radius: 10px !important;
        padding: 12px 16px !important;
        margin-bottom: 6px;
        transition: all 0.2s ease !important;
    }
    div[role="radiogroup"] label:hover {
        background: rgba(99, 102, 241, 0.08) !important;
        border-color: rgba(99, 102, 241, 0.4) !important;
        transform: translateX(4px);
    }
    .flashcard-box {
        background: linear-gradient(145deg, #1e293b, #0f172a);
        border: 1px solid rgba(99, 102, 241, 0.3);
        border-radius: 16px;
        padding: 28px;
        text-align: center;
        box-shadow: 0 10px 30px rgba(0, 0, 0, 0.4);
        margin: 15px 0;
    }
    .app-title {
        font-size: 2.6rem;
        font-weight: 700;
        letter-spacing: -0.03em;
        background: linear-gradient(135deg, #ffffff 30%, #94a3b8 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.2rem;
    }
    .app-subtitle {
        color: #64748b;
        font-size: 1rem;
        font-weight: 400;
        margin-bottom: 2rem;
    }
</style>
""", unsafe_allow_html=True)

SYSTEM_PROMPT = (
    "Your name is Jenny. You are a fast, high-performance AI study assistant with live web search capabilities. "
    "STRICT RULE: Do NOT use any emojis anywhere in your output under any circumstances. "
    "Keep responses clean, clear, well-structured, concise, and strictly professional."
)

if "messages" not in st.session_state:
    st.session_state.messages = [{"role": "system", "content": SYSTEM_PROMPT}]
if "study_notes" not in st.session_state:
    st.session_state.study_notes = ""
if "quiz_data" not in st.session_state:
    st.session_state.quiz_data = None
if "flashcards_data" not in st.session_state:
    st.session_state.flashcards_data = None
if "card_index" not in st.session_state:
    st.session_state.card_index = 0
if "show_answer" not in st.session_state:
    st.session_state.show_answer = False
if "active_model" not in st.session_state:
    st.session_state.active_model = "qwen/qwen3.8-27b"


def show_api_error(err):
    msg = str(err)
    if "429" in msg or "rate_limit_exceeded" in msg:
        st.error("Groq OTPM rate limit hit. Wait ~60 seconds or switch models in the sidebar.")
    else:
        st.error(f"Error: {msg}")


def parse_json_array(raw_text):
    cleaned = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", cleaned)
    if fence_match:
        cleaned = fence_match.group(1).strip()

    start = cleaned.find("[")
    end = cleaned.rfind("]")
    if start != -1 and end != -1 and end > start:
        cleaned = cleaned[start : end + 1]

    cleaned = re.sub(r",\s*([\]}])", r"\1", cleaned)

    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError:
        parsed = json.loads(cleaned, strict=False)

    if isinstance(parsed, dict):
        for val in parsed.values():
            if isinstance(val, list):
                return val
        raise ValueError("Expected a JSON list of items.")
    if not isinstance(parsed, list):
        raise ValueError("Model did not return a JSON array.")
    return parsed


def append_to_notes(new_section, title=None):
    block = f"## {title}\n\n{new_section.strip()}" if title else new_section.strip()
    if st.session_state.study_notes.strip():
        st.session_state.study_notes = f"{st.session_state.study_notes.rstrip()}\n\n---\n\n{block}"
    else:
        st.session_state.study_notes = block


def search_web(query):
    try:
        with DDGS() as ddgs:
            results = [r for r in ddgs.text(query, max_results=2)]
            if results:
                context = "Live Web Search Results:\n"
                for r in results:
                    snippet = (r.get("body") or "")[:180]
                    context += f"- {r.get('title')}: {snippet} ({r.get('href')})\n"
                return context
    except Exception as e:
        print(f"Search error: {e}")
    return ""


def extract_youtube_video_id(url):
    pattern = r'(?:v=|\/|youtu\.be\/)([a-zA-Z0-9_-]{11})'
    match = re.search(pattern, url)
    return match.group(1) if match else None


def get_youtube_study_material(video_id, url):
    transcript_text = None
    try:
        transcript_list = YouTubeTranscriptApi.list_transcripts(video_id)
        for t in transcript_list:
            if t.language_code.startswith("en"):
                transcript_text = " ".join([x["text"] for x in t.fetch()])
                break
        if not transcript_text:
            for t in transcript_list:
                transcript_text = " ".join([x["text"] for x in t.fetch()])
                break
    except Exception as e:
        print(f"Transcript API skipped: {e}")
    if not transcript_text:
        try:
            oembed_url = f"https://www.youtube.com/oembed?url={urllib.parse.quote(url)}&format=json"
            req = urllib.request.Request(oembed_url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req) as response:
                data = json.loads(response.read().decode())
                return (
                    f"YouTube Video Title: {data.get('title')}\n"
                    f"Channel: {data.get('author_name')}\n"
                    f"URL: {url}"
                )
        except Exception as oembed_err:
            print(f"oembed fallback error: {oembed_err}")
    return transcript_text


def generate_structured_notes(source_text, source_label="Notes"):
    prompt = (
        f"Transform the following {source_label} into brief, structured study notes "
        "with clear headings, short bullets, and key terms. Stay concise.\n"
        "Do NOT include any emojis anywhere in the response.\n\n"
        f"{source_text[:6000]}"
    )
    response = client.chat.completions.create(
        model=st.session_state.active_model,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=800,
        temperature=0.2,
    )
    return response.choices[0].message.content.strip()


def generate_quiz_from_notes(notes_text, num_questions, focus_topic=""):
    focus_line = f"Focus especially on: {focus_topic.strip()}.\n" if focus_topic.strip() else ""
    max_out = min(4096, max(600, num_questions * 140))
    prompt = (
        f"Read the study notes below and create a {num_questions}-question multiple-choice quiz.\n"
        f"{focus_line}"
        "Keep every question, option, and explanation concise so nothing gets cut off.\n"
        "Avoid unescaped double quotes inside strings; use single quotes if needed.\n"
        "Do NOT include any emojis anywhere in the response.\n"
        "Return ONLY a valid raw JSON array of objects with NO markdown formatting, NO backticks, and NO code blocks.\n"
        "Each object must have these exact keys:\n"
        "- \"question\": string\n"
        "- \"options\": list of 4 strings\n"
        "- \"answer\": string (must match one of the options exactly)\n"
        "- \"explanation\": string\n\n"
        f"Study Notes:\n{notes_text[:6000]}"
    )
    try:
        response = client.chat.completions.create(
            model=st.session_state.active_model,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=max_out,
            temperature=0.2,
        )
        raw_content = response.choices[0].message.content or ""
        return parse_json_array(raw_content)
    except Exception as e:
        show_api_error(e)
        return None


def generate_flashcards_from_notes(notes_text, num_cards=4, focus_topic=""):
    focus_line = f"Focus especially on: {focus_topic.strip()}.\n" if focus_topic.strip() else ""
    max_out = min(4096, max(500, num_cards * 95))
    prompt = (
        f"Read the study notes below and create a deck of {num_cards} short, high-yield flashcards.\n"
        f"{focus_line}"
        "Avoid unescaped double quotes inside strings; use single quotes if needed.\n"
        "Do NOT include any emojis anywhere in the response.\n"
        "Return ONLY a valid raw JSON array of objects with NO markdown formatting, NO backticks, and NO code blocks.\n"
        "Each object must have these exact keys:\n"
        "- \"front\": string (Question or Concept)\n"
        "- \"back\": string (Short Explanation or Answer)\n\n"
        f"Study Notes:\n{notes_text[:6000]}"
    )
    try:
        response = client.chat.completions.create(
            model=st.session_state.active_model,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=max_out,
            temperature=0.2,
        )
        raw_content = response.choices[0].message.content or ""
        return parse_json_array(raw_content)
    except Exception as e:
        show_api_error(e)
        return None


with st.sidebar:
    st.markdown("<h2 style='margin-bottom:0; color: #f3f4f6;'>Jenny AI</h2>", unsafe_allow_html=True)
    st.caption("Advanced Study Engine")
    st.markdown("---")
    model_choice = st.selectbox(
        "Groq Model:",
        options=[
            "qwen/qwen3.8-27b",
            "openai/gpt-oss-20b",
            "openai/gpt-oss-120b",
        ],
        index=0,
    )
    st.session_state.active_model = model_choice
    st.markdown("---")
    st.subheader("Auto Quiz from Notes")
    if st.session_state.study_notes.strip():
        st.caption(f"Notes ready ({len(st.session_state.study_notes)} chars)")
    else:
        st.caption("Add notes in the Notes section to auto-generate.")
    quiz_focus = st.text_input("Optional Quiz Focus:", placeholder="Leave blank to use all notes")
    num_q = st.number_input("Number of Questions:", min_value=1, max_value=30, value=5, step=1)
    if st.button("Generate Quiz from Notes"):
        if st.session_state.study_notes.strip():
            with st.spinner(f"Reading notes and generating {int(num_q)} questions..."):
                quiz_json = generate_quiz_from_notes(
                    st.session_state.study_notes,
                    num_questions=int(num_q),
                    focus_topic=quiz_focus,
                )
                if quiz_json:
                    st.session_state.quiz_data = quiz_json
                    st.success(f"Generated {len(quiz_json)} quiz questions from your notes.")
        else:
            st.warning("Add or save some notes first so the quiz has material to read.")
    st.markdown("---")
    st.subheader("Auto Flashcards from Notes")
    num_cards = st.number_input("Number of Flashcards:", min_value=1, max_value=40, value=6, step=1)
    fc_focus = st.text_input("Optional Flashcard Focus:", placeholder="Leave blank to use all notes")
    if st.button("Generate Flashcards from Notes"):
        if st.session_state.study_notes.strip():
            with st.spinner(f"Reading notes and generating {int(num_cards)} flashcards..."):
                fc_json = generate_flashcards_from_notes(
                    st.session_state.study_notes,
                    num_cards=int(num_cards),
                    focus_topic=fc_focus,
                )
                if fc_json:
                    st.session_state.flashcards_data = fc_json
                    st.session_state.card_index = 0
                    st.session_state.show_answer = False
                    st.success(f"Generated {len(fc_json)} flashcards from your notes.")
        else:
            st.warning("Add or save some notes first so flashcards have material to read.")
    st.markdown("---")
    if st.button("Clear Workspace"):
        st.session_state.messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        st.session_state.study_notes = ""
        st.session_state.quiz_data = None
        st.session_state.flashcards_data = None
        st.rerun()

st.markdown("<div class='app-title'>Jenny AI Suite</div>", unsafe_allow_html=True)
st.markdown(
    "<div class='app-subtitle'>High-speed study companion with persistent notes, auto-quizzes, auto-flashcards, "
    "live web search, and YouTube notes.</div>",
    unsafe_allow_html=True,
)

st.markdown("<div class='skeo-card'>", unsafe_allow_html=True)
st.markdown("### Study Notes Workspace")
notes_tab_edit, notes_tab_view, notes_tab_import = st.tabs([
    "Edit / Write Notes",
    "Rendered Notes View",
    "Import File / YouTube to Notes",
])

with notes_tab_edit:
    edited_notes = st.text_area(
        "Your Saved Notes:",
        value=st.session_state.study_notes,
        height=240,
        placeholder="Write or paste your study notes here. Both flashcards and quizzes read directly from this workspace.",
    )
    c_save, c_clear_notes = st.columns([1, 1])
    with c_save:
        if st.button("Save Notes"):
            st.session_state.study_notes = edited_notes
            st.success("Notes saved.")
    with c_clear_notes:
        if st.button("Clear Notes"):
            st.session_state.study_notes = ""
            st.rerun()
    st.download_button(
        label="Download Notes (.md)",
        data=st.session_state.study_notes or "# Study Notes\n",
        file_name="jenny_study_notes.md",
        mime="text/markdown",
    )

with notes_tab_view:
    if st.session_state.study_notes.strip():
        st.markdown(st.session_state.study_notes)
    else:
        st.info("Your notes workspace is empty.")

with notes_tab_import:
    sub_doc, sub_yt = st.tabs(["Upload / Paste Raw Notes", "YouTube Video Link"])
    with sub_doc:
        uploaded_file = st.file_uploader("Upload text or markdown notes:", type=["txt", "md"])
        raw_text_notes = st.text_area("Or paste raw study notes directly:", height=110)
        if st.button("Save & Polish into Notes"):
            text_content = ""
            if uploaded_file:
                text_content = uploaded_file.read().decode("utf-8")
            elif raw_text_notes.strip():
                text_content = raw_text_notes.strip()
            if text_content:
                try:
                    with st.spinner("Structuring notes..."):
                        structured = generate_structured_notes(text_content, source_label="raw study notes")
                        append_to_notes(structured, title="Structured Study Notes")
                    st.success("Added structured notes to your Notes workspace.")
                    st.rerun()
                except Exception as e:
                    show_api_error(e)
            else:
                st.warning("Please upload or paste notes first.")
    with sub_yt:
        yt_url = st.text_input("Paste YouTube Video URL:")
        if st.button("Extract Video & Save to Notes"):
            if yt_url.strip():
                v_id = extract_youtube_video_id(yt_url)
                if v_id:
                    try:
                        with st.spinner("Processing video and writing to Notes..."):
                            material = get_youtube_study_material(v_id, yt_url)
                            if material:
                                structured_yt = generate_structured_notes(
                                    material, source_label="YouTube video transcript/info"
                                )
                                append_to_notes(structured_yt, title=f"Video Notes ({v_id})")
                                st.success("Video notes saved to your Notes workspace.")
                                st.rerun()
                            else:
                                st.error("Could not fetch information for this video.")
                    except Exception as e:
                        show_api_error(e)
                else:
                    st.error("Invalid YouTube URL format.")
st.markdown("</div>", unsafe_allow_html=True)

if st.session_state.flashcards_data:
    st.markdown("<div class='skeo-card'>", unsafe_allow_html=True)
    st.markdown("### Interactive Flashcards Deck")
    total_cards = len(st.session_state.flashcards_data)
    current_idx = st.session_state.card_index
    card = st.session_state.flashcards_data[current_idx]
    st.caption(f"Card {current_idx + 1} of {total_cards}")
    if not st.session_state.show_answer:
        st.markdown(
            f"<div class='flashcard-box'><h4 style='color:#94a3b8;'>QUESTION</h4><h3>{card['front']}</h3></div>",
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            f"<div class='flashcard-box'><h4 style='color:#818cf8;'>ANSWER</h4><h3>{card['back']}</h3></div>",
            unsafe_allow_html=True,
        )
    col1, col2, col3 = st.columns([1, 1, 1])
    with col1:
        if st.button("Previous Card") and current_idx > 0:
            st.session_state.card_index -= 1
            st.session_state.show_answer = False
            st.rerun()
    with col2:
        if st.button("Flip Card"):
            st.session_state.show_answer = not st.session_state.show_answer
            st.rerun()
    with col3:
        if st.button("Next Card") and current_idx < total_cards - 1:
            st.session_state.card_index += 1
            st.session_state.show_answer = False
            st.rerun()
    if st.button("Close Flashcards"):
        st.session_state.flashcards_data = None
        st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)

if st.session_state.quiz_data:
    st.markdown("<div class='skeo-card'>", unsafe_allow_html=True)
    st.markdown("### Interactive Knowledge Check")
    with st.form("interactive_quiz_form"):
        user_answers = {}
        for idx, q in enumerate(st.session_state.quiz_data):
            st.markdown(f"**Q{idx+1}: {q['question']}**")
            user_answers[idx] = st.radio(
                f"Select answer for Question {idx+1}:",
                q["options"],
                key=f"q_{idx}",
                label_visibility="collapsed",
            )
            st.markdown("<br>", unsafe_allow_html=True)
        submitted = st.form_submit_button("Submit and Grade Answers")
        if submitted:
            score = 0
            total = len(st.session_state.quiz_data)
            for idx, q in enumerate(st.session_state.quiz_data):
                selected = user_answers[idx]
                correct = q["answer"]
                if selected == correct:
                    score += 1
                    st.success(f"Q{idx+1}: Correct. ({selected})")
                else:
                    st.error(f"Q{idx+1}: Incorrect. Your pick: {selected} | Correct: {correct}")
                st.info(f"Explanation: {q['explanation']}")
            st.markdown(f"### Final Score: {score} / {total}")
    if st.button("Close Quiz Window"):
        st.session_state.quiz_data = None
        st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)

st.markdown("### Live Assistant Chat")
for idx, message in enumerate(st.session_state.messages):
    if message["role"] == "system":
        continue
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message["role"] == "assistant":
            if st.button("Save Reply to Notes", key=f"save_msg_{idx}"):
                append_to_notes(message["content"], title="Assistant Summary")
                st.success("Saved reply to your Notes workspace.")
                st.rerun()

if prompt := st.chat_input("Ask Jenny anything or request study help..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
    with st.chat_message("assistant"):
        response_placeholder = st.empty()
        full_response = ""
        finish_reason = None
        try:
            search_context = search_web(prompt)
            recent_history = st.session_state.messages[-5:]
            api_messages = list(recent_history)
            if st.session_state.study_notes.strip():
                api_messages.insert(
                    -1,
                    {
                        "role": "system",
                        "content": f"Active Study Notes:\n{st.session_state.study_notes[:2500]}",
                    },
                )
            if search_context:
                api_messages.insert(-1, {"role": "system", "content": search_context})
            completion = client.chat.completions.create(
                model=st.session_state.active_model,
                messages=api_messages,
                max_tokens=450,
                stream=True,
            )
            for chunk in completion:
                choice = chunk.choices[0]
                if choice.finish_reason:
                    finish_reason = choice.finish_reason
                content = choice.delta.content or ""
                full_response += content
                response_placeholder.markdown(full_response + "▌")
            if finish_reason == "length":
                full_response += "\n\n*(Response hit the output limit—type 'continue' to finish the rest.)*"
            response_placeholder.markdown(full_response)
            st.session_state.messages.append({"role": "assistant", "content": full_response})
            st.rerun()
        except Exception as e:
            show_api_error(e)
