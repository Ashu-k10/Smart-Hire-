import html
from pathlib import Path

import pandas as pd
import streamlit as st

from questions import questions
from interview_agent import MockInterviewAgent
from report_generator import save_report


st.set_page_config(
    page_title="SmartHire | AI Interview Studio",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap');
:root { --line:rgba(164,190,255,.16); --muted:#9ba9c7; }
html,body,[data-testid="stAppViewContainer"] {
 background:radial-gradient(circle at 12% 8%,rgba(65,111,220,.22),transparent 30%),
 radial-gradient(circle at 88% 18%,rgba(117,74,205,.19),transparent 28%),
 #080d1b; color:#edf3ff; font-family:'DM Sans',sans-serif;
}
[data-testid="stHeader"] {background:transparent}
.block-container {padding-top:1.8rem;max-width:1450px}
h1,h2,h3,h4 {font-family:'Space Grotesk',sans-serif!important;color:#f3f6ff!important}
p,label,li {color:#dce6fb}
[data-testid="stSidebar"] {background:linear-gradient(180deg,rgba(13,21,42,.98),rgba(10,15,31,.98));border-right:1px solid var(--line)}
.glass-card {
 background:linear-gradient(135deg,rgba(35,51,88,.72),rgba(16,26,49,.58));
 border:1px solid rgba(173,196,255,.18);border-radius:22px;padding:1.3rem;
 box-shadow:0 12px 40px rgba(0,0,0,.22),inset 0 1px 0 rgba(255,255,255,.06);
 backdrop-filter:blur(18px);transition:transform .25s ease,border-color .25s ease,box-shadow .25s ease;
 height:100%;
}
.glass-card:hover {transform:translateY(-5px);border-color:rgba(112,190,255,.55);box-shadow:0 18px 48px rgba(27,104,214,.2)}
.eyebrow {color:#8fbaff;font-size:.76rem;font-weight:700;letter-spacing:.13em;text-transform:uppercase}
.hero-title {font:700 clamp(2.2rem,5vw,4.1rem) 'Space Grotesk';line-height:1.04;color:#f6f8ff;margin:.4rem 0 .8rem}
.gradient-text {background:linear-gradient(90deg,#86b5ff,#6be4e7,#b9a0ff);-webkit-background-clip:text;background-clip:text;color:transparent}
.muted {color:var(--muted)}
.pill {display:inline-block;padding:.32rem .7rem;border-radius:999px;border:1px solid rgba(120,170,255,.3);background:rgba(82,130,220,.12);color:#b9d2ff;font-size:.78rem}
.question-box {background:linear-gradient(135deg,rgba(39,63,111,.62),rgba(23,37,69,.7));border:1px solid rgba(121,168,255,.28);border-radius:20px;padding:1.35rem;margin:.7rem 0 1.2rem;box-shadow:inset 0 1px 0 rgba(255,255,255,.05)}
/* Sidebar navigation buttons: compact, pill-shaped and hover-responsive */
[data-testid="stSidebar"] .stButton > button {
    text-align: left !important;
    justify-content: flex-start !important;
    min-height: 2.65rem;
    margin: .16rem 0;
    padding-left: .95rem !important;
    border-radius: 12px !important;
    background: rgba(33, 48, 79, .48) !important;
    border: 1px solid rgba(150, 180, 240, .12) !important;
    box-shadow: none !important;
    transition: all .22s ease !important;
}
[data-testid="stSidebar"] .stButton > button:hover {
    transform: translateX(5px) !important;
    background: linear-gradient(100deg, rgba(55, 105, 205, .58), rgba(83, 75, 168, .52)) !important;
    border-color: rgba(108, 220, 230, .58) !important;
    box-shadow: 0 7px 22px rgba(40, 120, 210, .18) !important;
}
[data-testid="stSidebar"] .stButton > button[kind="primary"] {
    background: linear-gradient(100deg, #3268d8, #6556c9) !important;
    border-color: rgba(119, 226, 232, .5) !important;
}
.journey-card { min-height: 205px; }
.journey-card:hover {
    transform: translateY(-7px) scale(1.015);
    border-color: rgba(97, 228, 232, .62);
    box-shadow: 0 18px 42px rgba(27, 104, 214, .22), 0 0 20px rgba(97, 228, 232, .10);
}
.stButton>button,.stDownloadButton>button {border:1px solid rgba(133,180,255,.35)!important;border-radius:12px!important;color:#f7faff!important;background:linear-gradient(110deg,#3268d8,#6556c9)!important;font-weight:700!important;min-height:2.8rem;transition:all .22s ease!important;box-shadow:0 7px 20px rgba(51,100,213,.18)}
.stButton>button:hover,.stDownloadButton>button:hover {transform:translateY(-2px);border-color:rgba(119,226,232,.8)!important;box-shadow:0 10px 28px rgba(75,163,225,.28);filter:brightness(1.12)}
.stTextInput input,.stTextArea textarea,.stSelectbox div[data-baseweb="select"]>div {background:rgba(15,25,48,.78)!important;color:#f2f6ff!important;border:1px solid rgba(150,180,240,.22)!important;border-radius:12px!important}
[data-testid="stMetric"] {background:rgba(29,44,76,.55);border:1px solid var(--line);padding:1rem;border-radius:17px;backdrop-filter:blur(12px)}
[data-testid="stProgressBar"]>div>div {background:linear-gradient(90deg,#5d8eff,#62e1e5)}
[data-testid="stExpander"] {border:1px solid var(--line);border-radius:14px;background:rgba(20,30,55,.42)}
hr {border-color:rgba(164,190,255,.14)} footer {visibility:hidden}
</style>
""", unsafe_allow_html=True)

DEFAULTS = {
    "page": "Home", "student_name": "", "mode": "Full Interview", "topic": None,
    "agent": None, "selected_questions": [], "question_index": 0,
    "last_evaluation": None, "last_answer": "", "interview_started": False,
    "interview_finished": False, "report_text": None, "report_path": None,
}
for k, v in DEFAULTS.items():
    if k not in st.session_state:
        st.session_state[k] = v


def go(page):
    st.session_state.page = page


def reset_session():
    for k, v in DEFAULTS.items():
        st.session_state[k] = v
    st.session_state.page = "Interview Setup"


def make_report():
    if st.session_state.report_text is None and st.session_state.agent:
        report = st.session_state.agent.generate_final_report()
        st.session_state.report_text = report
        st.session_state.report_path = save_report(st.session_state.student_name, report)


def history_df():
    history = st.session_state.agent.history if st.session_state.agent else []
    return pd.DataFrame([{
        "Question": f"Q{i}", "Topic": x.get("topic", "General"),
        "Score": x.get("score", 0)
    } for i, x in enumerate(history, 1)])


topics = sorted({q.get("topic", "General") for q in questions})

with st.sidebar:
    st.markdown(
        '<div style="font-size:2rem">✦</div>'
        '<h2 style="margin:0">SmartHire</h2>'
        '<div class="muted">AI Interview Studio</div>',
        unsafe_allow_html=True,
    )
    st.markdown('<div class="eyebrow" style="margin:1.2rem 0 .55rem">MAIN MENU</div>', unsafe_allow_html=True)

    # Sidebar navigation uses Streamlit buttons instead of radio/list controls.
    nav_items = [
        ("⌂", "Home"),
        ("⚙", "Interview Setup"),
        ("▣", "Interview"),
        ("✦", "AI Evaluation"),
        ("▥", "Performance Dashboard"),
        ("▤", "Report"),
    ]
    for icon, page_name in nav_items:
        active = st.session_state.page == page_name
        label = f"{icon}   {page_name}"
        if st.button(
            label,
            key=f"nav_{page_name}",
            use_container_width=True,
            type="primary" if active else "secondary",
        ):
            st.session_state.page = page_name
            st.rerun()

    st.divider()
    if st.session_state.student_name:
        st.caption("CURRENT CANDIDATE")
        st.markdown(
            f'<span class="pill">{html.escape(st.session_state.student_name)}</span>',
            unsafe_allow_html=True,
        )
    if st.session_state.interview_started and not st.session_state.interview_finished:
        total = len(st.session_state.selected_questions)
        done = len(st.session_state.agent.history) if st.session_state.agent else 0
        st.caption(f"Progress · {done}/{total}")
        st.progress(done / total if total else 0)


# HOME
if st.session_state.page == "Home":
    st.markdown('<div class="eyebrow">SMARTHIRE · AI-POWERED ASSESSMENT</div>', unsafe_allow_html=True)
    st.markdown('<div class="hero-title">Meet your next<br><span class="gradient-text">interview advantage.</span></div>', unsafe_allow_html=True)
    st.markdown('<p class="muted" style="font-size:1.08rem;max-width:760px">Practice technical interviews, receive structured AI feedback, track performance, and download a detailed report — all in one workspace.</p>', unsafe_allow_html=True)
    a, b, _ = st.columns([1.2, 1.6, 4])
    if a.button("Start an interview →", use_container_width=True):
        go("Interview Setup"); st.rerun()
    if b.button("View performance dashboard", use_container_width=True):
        go("Performance Dashboard"); st.rerun()
    st.write("")
    cols = st.columns(3)
    cards = [
        ("🎯", "Adaptive practice", "Choose a complete mock interview or focus on one technical topic."),
        ("🧠", "LLM-powered feedback", "Receive a score, evaluation, missing concepts and an improved answer."),
        ("📈", "Progress insights", "Review question-wise scores and an overall performance summary."),
    ]
    for c, (icon, title, desc) in zip(cols, cards):
        with c:
            st.markdown(f'<div class="glass-card"><div style="font-size:1.7rem">{icon}</div><h3>{title}</h3><div class="muted">{desc}</div></div>', unsafe_allow_html=True)
    st.write("")
    # Hoverable feature tiles replace the plain step list.
    st.markdown("### Your interview journey")
    journey = st.columns(4)
    journey_items = [
        ("01", "Configure", "Add your name and choose a full or topic-wise interview.", "⚙️"),
        ("02", "Practice", "Answer technical questions in the live interview workspace.", "💬"),
        ("03", "Improve", "Review AI scores, missing concepts and suggested answers.", "🧠"),
        ("04", "Track", "Explore your performance and download your report.", "📊"),
    ]
    for col, (number, title, description, icon) in zip(journey, journey_items):
        with col:
            st.markdown(
                f'<div class="glass-card journey-card">'
                f'<div class="eyebrow">STEP {number}</div>'
                f'<div style="font-size:1.7rem;margin:.55rem 0">{icon}</div>'
                f'<h3 style="margin:.2rem 0">{title}</h3>'
                f'<div class="muted">{description}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )

    st.write("")
    x, z = st.columns([1.5, 1])
    with x:
        st.markdown(
            '<div class="glass-card"><div class="eyebrow">YOUR WORKSPACE</div>'
            '<h3>Everything in one place</h3>'
            '<p class="muted">Move from interview setup to answer evaluation, performance analytics '
            'and your downloadable report without leaving the SmartHire workspace.</p></div>',
            unsafe_allow_html=True,
        )
    with z:
        st.markdown(
            f'<div class="glass-card"><div class="eyebrow">QUESTION BANK</div>'
            f'<div style="font-size:2.2rem;font-weight:700">{len(questions)}</div>'
            f'<div class="muted">Configured questions</div>'
            f'<div style="font-size:2.2rem;font-weight:700;margin-top:1rem">{len(topics)}</div>'
            f'<div class="muted">Technical topics</div></div>',
            unsafe_allow_html=True,
        )


# SETUP
elif st.session_state.page == "Interview Setup":
    st.markdown('<div class="eyebrow">STEP 01 · CONFIGURE YOUR SESSION</div>', unsafe_allow_html=True)
    st.title("Interview setup")
    st.caption("Choose your interview format and personalize the session.")
    with st.container(border=True):
        name = st.text_input("Candidate name", value=st.session_state.student_name, placeholder="Enter your full name")
        mode = st.radio("Interview mode", ["Full Interview", "Topic-wise Interview"], horizontal=True)
        topic = st.selectbox("Choose a technical topic", topics) if mode == "Topic-wise Interview" else None
        selected_count = len(questions) if mode == "Full Interview" else sum(q.get("topic") == topic for q in questions)
        st.info(f"Session contains {selected_count} question(s)." if mode == "Full Interview" else f"{selected_count} question(s) from {topic}.")
        if st.button("Create interview session →", use_container_width=True):
            if not name.strip():
                st.error("Please enter the candidate name.")
            elif selected_count == 0:
                st.error("No questions are configured for this topic.")
            else:
                selected = list(questions) if mode == "Full Interview" else [q for q in questions if q.get("topic") == topic]
                st.session_state.student_name = name.strip()
                st.session_state.mode = mode
                st.session_state.topic = topic
                st.session_state.agent = MockInterviewAgent(name.strip())
                st.session_state.selected_questions = selected
                st.session_state.question_index = 0
                st.session_state.last_evaluation = None
                st.session_state.last_answer = ""
                st.session_state.interview_started = True
                st.session_state.interview_finished = False
                st.session_state.report_text = None
                st.session_state.report_path = None
                go("Interview"); st.rerun()


# INTERVIEW
elif st.session_state.page == "Interview":
    st.markdown('<div class="eyebrow">STEP 02 · CANDIDATE RESPONSE</div>', unsafe_allow_html=True)
    st.title("Live interview")
    if not st.session_state.interview_started or not st.session_state.agent:
        st.info("Set up an interview before opening this page.")
        if st.button("Go to interview setup"):
            go("Interview Setup"); st.rerun()
    elif st.session_state.interview_finished:
        st.success("This interview has been completed.")
        if st.button("Open performance dashboard"):
            go("Performance Dashboard"); st.rerun()
    else:
        total = len(st.session_state.selected_questions)
        idx = st.session_state.question_index
        done = len(st.session_state.agent.history)
        st.progress(done / total if total else 0)
        st.caption(f"Question {min(idx + 1, total)} of {total} · {done} evaluated")
        if idx >= total:
            st.session_state.interview_finished = True
            make_report(); st.rerun()
        else:
            item = st.session_state.selected_questions[idx]
            st.markdown(f'<div class="question-box"><div class="eyebrow">{html.escape(item.get("topic", "General"))} · QUESTION {idx+1}</div><h3>{html.escape(item["question"])}</h3></div>', unsafe_allow_html=True)
            with st.form(f"answer_form_{idx}"):
                answer = st.text_area("Your answer", height=220, placeholder="Explain your approach clearly. Include examples where useful.", key=f"answer_{idx}")
                submit = st.form_submit_button("Submit answer for AI evaluation →")
            if submit:
                if not answer.strip():
                    st.warning("Write an answer before submitting.")
                else:
                    with st.spinner("Llama 3 is evaluating your answer..."):
                        evaluation = st.session_state.agent.evaluate_answer(item.get("topic", "General"), item["question"], answer.strip())
                    st.session_state.last_answer = answer.strip()
                    st.session_state.last_evaluation = evaluation
                    go("AI Evaluation"); st.rerun()


# EVALUATION
elif st.session_state.page == "AI Evaluation":
    st.markdown('<div class="eyebrow">STEP 03 · FEEDBACK AND IMPROVEMENT</div>', unsafe_allow_html=True)
    st.title("AI evaluation")
    if not st.session_state.agent or not st.session_state.agent.history:
        st.info("Submit an interview answer to see its evaluation.")
        if st.button("Go to interview"):
            go("Interview"); st.rerun()
    else:
        item = st.session_state.agent.history[-1]
        score = int(item.get("score", 0))
        a, b, c = st.columns(3)
        a.metric("Latest score", f"{score}/10")
        b.metric("Answers evaluated", len(st.session_state.agent.history))
        c.metric("Current average", f"{st.session_state.agent.total_score / len(st.session_state.agent.history):.2f}/10")
        st.markdown(f'<div class="question-box"><div class="eyebrow">{html.escape(item.get("topic", "General"))}</div><h3>{html.escape(item.get("question", ""))}</h3></div>', unsafe_allow_html=True)
        with st.expander("Your submitted answer"):
            st.write(item.get("answer", ""))
        st.markdown("### Interviewer feedback")
        st.markdown(item.get("evaluation", "No evaluation returned."))
        x, y = st.columns(2)
        if x.button("Continue to next question →", use_container_width=True):
            st.session_state.question_index += 1
            st.session_state.last_evaluation = None
            st.session_state.last_answer = ""
            go("Interview"); st.rerun()
        if y.button("View performance dashboard", use_container_width=True):
            go("Performance Dashboard"); st.rerun()


# PERFORMANCE DASHBOARD
elif st.session_state.page == "Performance Dashboard":
    st.markdown('<div class="eyebrow">STEP 04 · PERFORMANCE ANALYTICS</div>', unsafe_allow_html=True)
    st.title("Performance dashboard")
    if not st.session_state.agent or not st.session_state.agent.history:
        st.info("Your analytics will appear after you answer interview questions.")
        if st.button("Start an interview"):
            go("Interview Setup"); st.rerun()
    else:
        df = history_df()
        hist = st.session_state.agent.history
        n = len(hist)
        total_score = st.session_state.agent.total_score
        avg = total_score / n
        best = max(x.get("score", 0) for x in hist)
        a, b, c, d = st.columns(4)
        a.metric("Questions answered", n)
        b.metric("Total score", f"{total_score}/{n*10}")
        c.metric("Average score", f"{avg:.2f}/10")
        d.metric("Best answer", f"{best}/10")
        left, right = st.columns(2)
        with left:
            st.markdown("### Question-wise scores")
            st.bar_chart(df.set_index("Question")[["Score"]], height=300)
        with right:
            st.markdown("### Topic performance")
            topic_df = df.groupby("Topic", as_index=False)["Score"].mean().rename(columns={"Score": "Average score"})
            st.bar_chart(topic_df.set_index("Topic"), height=300)
        st.markdown("### Answer history")
        st.dataframe(df, use_container_width=True, hide_index=True)
        if st.session_state.interview_finished:
            st.success("Interview completed — your final report is ready.")
            if st.button("Open final report →"):
                go("Report"); st.rerun()
        elif st.button("Continue interview →"):
            go("Interview"); st.rerun()


# REPORT
elif st.session_state.page == "Report":
    st.markdown('<div class="eyebrow">STEP 05 · YOUR INTERVIEW SUMMARY</div>', unsafe_allow_html=True)
    st.title("Interview report")
    if not st.session_state.agent or not st.session_state.agent.history:
        st.info("Complete at least one question to generate a report.")
        if st.button("Go to interview setup"):
            go("Interview Setup"); st.rerun()
    else:
        st.caption(f"Candidate: {st.session_state.student_name}")
        if st.session_state.interview_finished:
            make_report()
            st.success("Final report generated and saved.")
        else:
            st.warning("This is a progress report. Complete the interview to generate the final report.")
        hist = st.session_state.agent.history
        n = len(hist)
        avg = st.session_state.agent.total_score / n
        a, b, c = st.columns(3)
        a.metric("Questions evaluated", n)
        b.metric("Total score", f"{st.session_state.agent.total_score}/{n*10}")
        c.metric("Average score", f"{avg:.2f}/10")
        if st.session_state.report_text:
            report_text = st.session_state.report_text
            st.text_area("Report contents", report_text, height=420)
            filename = Path(st.session_state.report_path or "SmartHire_Report.txt").name
            st.download_button("⬇ Download report (.txt)", report_text.encode("utf-8"), file_name=filename, mime="text/plain", use_container_width=True)
        else:
            preview = st.session_state.agent.generate_final_report()
            st.text_area("Progress report preview", preview, height=360)
        with st.expander("Question-by-question breakdown"):
            for i, entry in enumerate(hist, 1):
                st.markdown(f"**Q{i} · {entry.get('topic', 'General')} · {entry.get('score', 0)}/10**")
                st.write(entry.get("question", ""))
                st.write("**Your answer:** " + entry.get("answer", ""))
                st.write(entry.get("evaluation", ""))
                st.divider()
        if st.button("＋ Start a new interview", use_container_width=True):
            reset_session(); st.rerun()


st.markdown('<div style="text-align:center;padding:2rem 0 0;color:#7183a8;font-size:.78rem"> SMART HIRE AI AGENT · BUILT WITH PYTHON & STREAMLIT</div>', unsafe_allow_html=True)
