from __future__ import annotations

import html
import json
import re
import time
from datetime import datetime
from pathlib import Path

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from interview_agent import MockInterviewAgent
from questions import questions
from report_generator import save_report


st.set_page_config(
    page_title="SmartHire | 3D AI Mock Interview Platform",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ---------------------------------------------------------------------------
# Backend Domain Mapping & Separated Preview Data
# ---------------------------------------------------------------------------
DOMAINS = [
    {
        "id": "Python",
        "backend_topic": "Python",
        "short": "Python",
        "tagline": "Data structures, mutability, memory & runtime idioms",
        "color": "#22d3ee",
    },
    {
        "id": "Object-Oriented Programming",
        "backend_topic": "OOP",
        "short": "OOP",
        "tagline": "Encapsulation, abstraction, inheritance & polymorphism",
        "color": "#60a5fa",
    },
    {
        "id": "Machine Learning",
        "backend_topic": "Machine Learning",
        "short": "ML",
        "tagline": "Supervised/unsupervised paradigms, bias-variance & metrics",
        "color": "#818cf8",
    },
    {
        "id": "Deep Learning",
        "backend_topic": "Deep Learning",
        "short": "DL",
        "tagline": "Neural architectures, activations & optimization dynamics",
        "color": "#a78bfa",
    },
    {
        "id": "Transformers",
        "backend_topic": "Transformer",
        "short": "Transformers",
        "tagline": "Self-attention, Q/K/V projections & positional encoding",
        "color": "#2dd4bf",
    },
    {
        "id": "Large Language Models",
        "backend_topic": "LLM",
        "short": "LLMs",
        "tagline": "Next-token pretraining, fine-tuning, alignment & inference",
        "color": "#38bdf8",
    },
    {
        "id": "RAG",
        "backend_topic": "RAG",
        "short": "RAG",
        "tagline": "Chunking, embeddings, vector retrieval & grounded answers",
        "color": "#34d399",
    },
    {
        "id": "AI Agents",
        "backend_topic": "AI Agent",
        "short": "AI Agents",
        "tagline": "Goal planning, tool calling, memory & observation loops",
        "color": "#e879f9",
    },
]

DOMAIN_BY_ID = {d["id"]: d for d in DOMAINS}
DOMAIN_BY_BACKEND = {d["backend_topic"]: d for d in DOMAINS}

# Clearly separated realistic preview question supplements (used only when
# requesting multiple questions per domain or when Preview Mode is selected).
PREVIEW_SUPPLEMENT_QUESTIONS = [
    {
        "topic": "Python",
        "difficulty": "Intermediate",
        "question": "How do Python generators and iterators improve memory efficiency in data pipelines?",
    },
    {
        "topic": "Python",
        "difficulty": "Advanced",
        "question": "Explain the Global Interpreter Lock (GIL) and when to choose asyncio vs multiprocessing.",
    },
    {
        "topic": "OOP",
        "difficulty": "Intermediate",
        "question": "When should you prefer composition over inheritance in scalable Python design?",
    },
    {
        "topic": "OOP",
        "difficulty": "Advanced",
        "question": "How do abstract base classes (abc.ABC) and typing.Protocol support clean polymorphism?",
    },
    {
        "topic": "Machine Learning",
        "difficulty": "Intermediate",
        "question": "Explain the bias-variance tradeoff and how L1/L2 regularization mitigates overfitting.",
    },
    {
        "topic": "Machine Learning",
        "difficulty": "Advanced",
        "question": "How do you handle severe class imbalance and select metrics like PR-AUC vs ROC-AUC?",
    },
    {
        "topic": "Deep Learning",
        "difficulty": "Intermediate",
        "question": "Compare Batch Normalization and Layer Normalization and where each works best.",
    },
    {
        "topic": "Deep Learning",
        "difficulty": "Advanced",
        "question": "How do residual skip connections prevent vanishing gradients in deep neural networks?",
    },
    {
        "topic": "Transformer",
        "difficulty": "Intermediate",
        "question": "Why does multi-head self-attention scale dot products by 1/sqrt(d_k) before softmax?",
    },
    {
        "topic": "Transformer",
        "difficulty": "Advanced",
        "question": "Explain how KV caching accelerates autoregressive Transformer decoding latency.",
    },
    {
        "topic": "LLM",
        "difficulty": "Intermediate",
        "question": "Compare full fine-tuning, LoRA, and alignment techniques such as RLHF/DPO.",
    },
    {
        "topic": "LLM",
        "difficulty": "Advanced",
        "question": "How do temperature, top-p sampling, and quantization affect LLM quality and throughput?",
    },
    {
        "topic": "RAG",
        "difficulty": "Intermediate",
        "question": "How do chunk size, overlap, and cross-encoder reranking impact RAG retrieval precision?",
    },
    {
        "topic": "RAG",
        "difficulty": "Advanced",
        "question": "How do you evaluate a production RAG pipeline for faithfulness and context recall?",
    },
    {
        "topic": "AI Agent",
        "difficulty": "Intermediate",
        "question": "Describe the ReAct loop and how guardrails prevent infinite tool-calling cycles.",
    },
    {
        "topic": "AI Agent",
        "difficulty": "Advanced",
        "question": "How should an AI agent separate short-term working memory from long-term retrieval memory?",
    },
]

# Separated sample history & reports for initial dashboard/analytics/reports preview
SAMPLE_TREND_HISTORY = [
    {"session": "Nov 18", "topic": "OOP", "score": 5.5},
    {"session": "Nov 22", "topic": "Python", "score": 6.4},
    {"session": "Nov 26", "topic": "Machine Learning", "score": 7.0},
    {"session": "Nov 29", "topic": "Deep Learning", "score": 6.6},
    {"session": "Dec 03", "topic": "RAG", "score": 7.8},
    {"session": "Dec 05", "topic": "Full Track", "score": 8.4},
]

SAMPLE_SUBJECT_SCORES = [
    {"topic": "Python", "score": 8.8, "questions": 6},
    {"topic": "OOP", "score": 7.9, "questions": 4},
    {"topic": "Machine Learning", "score": 7.5, "questions": 5},
    {"topic": "Deep Learning", "score": 6.6, "questions": 4},
    {"topic": "Transformer", "score": 8.2, "questions": 4},
    {"topic": "LLM", "score": 8.0, "questions": 5},
    {"topic": "RAG", "score": 7.8, "questions": 4},
    {"topic": "AI Agent", "score": 7.1, "questions": 3},
]

SAMPLE_REPORTS = [
    {
        "id": "sample-104",
        "candidate_name": "Demo Candidate",
        "date": "2026-12-05 19:40",
        "topic": "Full Track (8 Domains)",
        "difficulty": "Intermediate",
        "total_questions": 8,
        "total_score": 67,
        "max_score": 80,
        "average_score": 8.38,
        "summary": "Excellent performance. Strong technical clarity across Transformers, RAG, and Python fundamentals.",
        "filename": "Marvellous_AI_Agent_Demo_Candidate_Interview_Report_05_12_2026.txt",
        "is_sample": True,
        "report_text": (
            "==================================================\n"
            "             Marvellous Infosystems\n"
            "              AI Mock Interview Report\n"
            "==================================================\n\n"
            "Student Name : Demo Candidate\n"
            "Total Questions Asked : 8\n"
            "Total Score           : 67\n"
            "Average Score         : 8.38/10\n\n"
            "==================================================\n"
            "                Overall Performance\n"
            "==================================================\n"
            "Excellent performance.\n"
            "Student has strong technical clarity and communication skills.\n"
        ),
    },
    {
        "id": "sample-103",
        "candidate_name": "Demo Candidate",
        "date": "2026-12-03 15:15",
        "topic": "RAG",
        "difficulty": "Intermediate",
        "total_questions": 3,
        "total_score": 23,
        "max_score": 30,
        "average_score": 7.67,
        "summary": "Good performance. Solid grasp of vector retrieval; deepen discussion on cross-encoder reranking.",
        "filename": "Marvellous_AI_Agent_Demo_Candidate_RAG_03_12_2026.txt",
        "is_sample": True,
        "report_text": (
            "==================================================\n"
            "             Marvellous Infosystems\n"
            "              AI Mock Interview Report\n"
            "==================================================\n\n"
            "Student Name : Demo Candidate\n"
            "Total Questions Asked : 3\n"
            "Total Score           : 23\n"
            "Average Score         : 7.67/10\n\n"
            "==================================================\n"
            "                Overall Performance\n"
            "==================================================\n"
            "Good performance.\n"
            "Student should add more examples and technical depth in answers.\n"
        ),
    },
    {
        "id": "sample-102",
        "candidate_name": "Demo Candidate",
        "date": "2026-11-29 11:05",
        "topic": "Deep Learning",
        "difficulty": "Beginner",
        "total_questions": 3,
        "total_score": 19,
        "max_score": 30,
        "average_score": 6.33,
        "summary": "Good performance. Clear activation explanation; review LayerNorm vs BatchNorm and skip connections.",
        "filename": "Marvellous_AI_Agent_Demo_Candidate_DL_29_11_2026.txt",
        "is_sample": True,
        "report_text": (
            "==================================================\n"
            "             Marvellous Infosystems\n"
            "              AI Mock Interview Report\n"
            "==================================================\n\n"
            "Student Name : Demo Candidate\n"
            "Total Questions Asked : 3\n"
            "Total Score           : 19\n"
            "Average Score         : 6.33/10\n\n"
            "==================================================\n"
            "                Overall Performance\n"
            "==================================================\n"
            "Good performance.\n"
            "Student should add more examples and technical depth in answers.\n"
        ),
    },
]

SAMPLE_EVALUATION_PREVIEW = {
    "topic": "Transformer",
    "question": "Explain self-attention mechanism in Transformer.",
    "answer": (
        "Self-attention projects each token into Query, Key, and Value vectors. "
        "It computes dot products between Queries and Keys, divides by sqrt(d_k), "
        "applies softmax to obtain attention weights, and produces a weighted sum of Values."
    ),
    "score": 8,
    "accuracy": 86,
    "clarity": 84,
    "communication": 82,
    "strengths": [
        "Accurately described Q, K, and V vector projections and softmax-weighted aggregation.",
        "Identified scaled dot-product normalization by sqrt(d_k) to stabilize gradients.",
    ],
    "improvements": [
        "Explain how multi-head attention captures multiple representation subspaces in parallel.",
        "Mention O(n^2) sequence complexity and causal masking in autoregressive decoders.",
    ],
    "ideal_answer": (
        "Self-attention lets every token weigh the relevance of all other tokens in parallel. "
        "Each token embedding is projected into Query (Q), Key (K), and Value (V) matrices, "
        "computing Softmax((QK^T)/sqrt(d_k))V. Using multiple attention heads allows the model "
        "to attend to syntactic and semantic relationships simultaneously."
    ),
    "suggestion": "Compare self-attention parallelism directly against sequential RNN bottlenecks.",
    "raw": "Sample Preview Evaluation (visit Mock Interview to run your own live session).",
    "is_sample": True,
}


# ---------------------------------------------------------------------------
# Cached Helpers & Theme CSS
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def get_backend_catalog():
    """Cache base backend questions from questions.py."""
    counts = {}
    samples = {}
    for item in questions:
        t = item.get("topic", "General")
        counts[t] = counts.get(t, 0) + 1
        samples.setdefault(t, item.get("question", ""))
    return sorted(counts.keys()), counts, samples, len(questions)


@st.cache_data(show_spinner=False)
def get_theme_css(reduced_motion: bool = False) -> str:
    """Return Linear/Vercel/Framer-inspired dark 3D glassmorphic + neumorphic CSS."""
    motion_block = (
        ".glass-card, .domain-card, .stButton > button { transition: none !important; }"
        ".pulse-dot, .orb-ambient { animation: none !important; }"
        if reduced_motion
        else ""
    )
    return f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&family=Space+Grotesk:wght@500;600;700&display=swap');

:root {{
    --bg-abyss: #040712;
    --bg-panel: rgba(12, 19, 39, 0.78);
    --line: rgba(255, 255, 255, 0.09);
    --line-accent: rgba(34, 211, 238, 0.48);
    --text-main: #f1f5ff;
    --text-soft: #cbd5f0;
    --muted: #8b9cc2;
    --cyan: #22d3ee;
    --blue: #3b82f6;
    --violet: #8b5cf6;
}}

html, body, [data-testid="stAppViewContainer"] {{
    background:
        radial-gradient(circle at 12% 8%, rgba(59, 130, 246, 0.17), transparent 36%),
        radial-gradient(circle at 86% 16%, rgba(139, 92, 246, 0.16), transparent 34%),
        radial-gradient(circle at 50% 92%, rgba(34, 211, 238, 0.09), transparent 40%),
        linear-gradient(180deg, #040712 0%, #070c1c 58%, #040712 100%);
    color: var(--text-main);
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
}}

/* Spatial 3D perspective grid */
[data-testid="stAppViewContainer"]::before {{
    content: "";
    position: fixed;
    inset: 0;
    pointer-events: none;
    background-image:
        linear-gradient(to right, rgba(148, 185, 255, 0.045) 1px, transparent 1px),
        linear-gradient(to bottom, rgba(148, 185, 255, 0.045) 1px, transparent 1px);
    background-size: 56px 56px;
    mask-image: radial-gradient(ellipse 85% 68% at 50% 22%, #000 35%, transparent 100%);
    -webkit-mask-image: radial-gradient(ellipse 85% 68% at 50% 22%, #000 35%, transparent 100%);
    z-index: 0;
}}

[data-testid="stHeader"] {{
    background: transparent;
}}

.block-container {{
    padding-top: 1.4rem;
    padding-bottom: 2.5rem;
    max-width: 1440px;
    position: relative;
    z-index: 1;
}}

h1, h2, h3, h4 {{
    font-family: 'Space Grotesk', -apple-system, BlinkMacSystemFont, sans-serif !important;
    color: #f8faff !important;
    letter-spacing: -0.025em;
}}

p, label, li {{
    color: var(--text-soft);
}}

/* Collapsible 3D Glass Sidebar */
[data-testid="stSidebar"] {{
    background: linear-gradient(180deg, rgba(7, 11, 25, 0.98), rgba(4, 7, 18, 0.99));
    border-right: 1px solid rgba(255, 255, 255, 0.08);
    box-shadow: 16px 0 48px rgba(0, 0, 0, 0.45);
}}

[data-testid="stSidebar"] .stButton > button {{
    text-align: left !important;
    justify-content: flex-start !important;
    min-height: 2.6rem !important;
    margin: 0.14rem 0 !important;
    padding: 0.5rem 0.9rem !important;
    border-radius: 12px !important;
    background: rgba(16, 24, 48, 0.52) !important;
    border: 1px solid rgba(255, 255, 255, 0.07) !important;
    border-bottom: 2px solid rgba(3, 6, 16, 0.9) !important;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.25), inset 0 1px 0 rgba(255, 255, 255, 0.05) !important;
    font-family: 'Space Grotesk', sans-serif !important;
    font-size: 0.88rem !important;
    transition: transform 0.18s ease, border-color 0.18s ease, box-shadow 0.18s ease !important;
}}

[data-testid="stSidebar"] .stButton > button:hover {{
    transform: translateX(5px) !important;
    border-color: rgba(34, 211, 238, 0.45) !important;
    background: linear-gradient(110deg, rgba(37, 99, 235, 0.28), rgba(124, 58, 237, 0.24)) !important;
}}

[data-testid="stSidebar"] .stButton > button[kind="primary"],
[data-testid="stSidebar"] .stButton > button[data-testid*="primary"] {{
    background: linear-gradient(105deg, rgba(37, 99, 235, 0.42), rgba(109, 40, 217, 0.36)) !important;
    border: 1px solid rgba(34, 211, 238, 0.55) !important;
    border-bottom: 2px solid rgba(15, 23, 42, 0.95) !important;
    box-shadow: 0 10px 24px -6px rgba(59, 130, 246, 0.42), inset 0 1px 0 rgba(255, 255, 255, 0.18) !important;
    transform: translateX(3px);
}}

/* Typography & Badges */
.eyebrow {{
    font-family: 'JetBrains Mono', monospace;
    color: #38bdf8;
    font-size: 0.72rem;
    font-weight: 600;
    letter-spacing: 0.16em;
    text-transform: uppercase;
}}

.live-badge {{
    display: inline-flex;
    align-items: center;
    gap: 0.52rem;
    padding: 0.36rem 0.85rem;
    border-radius: 999px;
    background: linear-gradient(135deg, rgba(18, 30, 62, 0.82), rgba(10, 16, 36, 0.88));
    border: 1px solid rgba(56, 189, 248, 0.32);
    box-shadow: 0 8px 22px rgba(0, 0, 0, 0.32), inset 0 1px 0 rgba(255, 255, 255, 0.14);
    color: #bae6fd;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.72rem;
    font-weight: 600;
    letter-spacing: 0.12em;
    text-transform: uppercase;
}}

.pulse-dot {{
    width: 8px;
    height: 8px;
    border-radius: 999px;
    background: #22d3ee;
    box-shadow: 0 0 10px #22d3ee, 0 0 18px rgba(34, 211, 238, 0.65);
    animation: pulseGlow 2.2s ease-in-out infinite;
}}

@keyframes pulseGlow {{
    0%, 100% {{ transform: scale(0.92); opacity: 0.82; }}
    50% {{ transform: scale(1.22); opacity: 1; }}
}}

.hero-title {{
    font: 700 clamp(2.45rem, 4.6vw, 4.05rem)/1.03 'Space Grotesk', sans-serif;
    color: #f8faff;
    margin: 0.9rem 0 0.95rem;
    text-shadow: 0 14px 40px rgba(30, 64, 175, 0.36);
}}

.gradient-text {{
    background: linear-gradient(95deg, #60a5fa 0%, #22d3ee 48%, #a78bfa 100%);
    -webkit-background-clip: text;
    background-clip: text;
    color: transparent;
}}

.muted {{
    color: var(--muted);
}}

.pill {{
    display: inline-flex;
    align-items: center;
    gap: 0.4rem;
    padding: 0.3rem 0.72rem;
    border-radius: 999px;
    border: 1px solid rgba(148, 184, 255, 0.25);
    background: rgba(37, 99, 235, 0.14);
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.08);
    color: #cfe2ff;
    font-size: 0.76rem;
    font-weight: 600;
}}

/* Navbar strip */
.top-nav-bar {{
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 1rem;
    padding: 0.72rem 1.15rem;
    margin-bottom: 1.5rem;
    border-radius: 18px;
    background: linear-gradient(145deg, rgba(14, 22, 46, 0.82), rgba(8, 13, 28, 0.88));
    border: 1px solid rgba(255, 255, 255, 0.09);
    box-shadow: 0 18px 36px -14px rgba(0, 0, 0, 0.75), inset 0 1px 0 rgba(255, 255, 255, 0.12);
    backdrop-filter: blur(18px);
}}

/* 3D Glassmorphic + Neumorphic Cards */
.glass-card {{
    position: relative;
    overflow: hidden;
    background: linear-gradient(155deg, rgba(19, 30, 62, 0.76), rgba(9, 14, 32, 0.88));
    border: 1px solid rgba(255, 255, 255, 0.09);
    border-bottom: 2px solid rgba(59, 130, 246, 0.26);
    border-radius: 20px;
    padding: 1.35rem;
    box-shadow:
        0 22px 48px -15px rgba(2, 6, 23, 0.85),
        0 4px 16px rgba(37, 99, 235, 0.08),
        inset 0 1px 0 rgba(255, 255, 255, 0.12);
    backdrop-filter: blur(18px);
    transform: perspective(1050px) rotateX(0deg) rotateY(0deg) translateZ(0);
    transition: transform 0.25s cubic-bezier(0.22, 1, 0.36, 1), border-color 0.25s ease, box-shadow 0.25s ease;
    height: 100%;
}}

.glass-card::before {{
    content: "";
    position: absolute;
    inset: 0;
    background: radial-gradient(circle at 18% 0%, rgba(34, 211, 238, 0.11), transparent 55%);
    pointer-events: none;
}}

.glass-card::after {{
    content: "";
    position: absolute;
    top: -120%;
    left: -65%;
    width: 55%;
    height: 300%;
    background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.07), transparent);
    transform: rotate(24deg);
    transition: left 0.55s ease;
    pointer-events: none;
}}

.glass-card:hover {{
    transform: perspective(1050px) rotateX(3deg) rotateY(-3deg) translateY(-6px);
    border-color: rgba(34, 211, 238, 0.45);
    box-shadow:
        0 28px 56px -14px rgba(2, 6, 23, 0.9),
        0 12px 30px rgba(34, 211, 238, 0.16),
        inset 0 1px 0 rgba(255, 255, 255, 0.2);
}}

.glass-card:hover::after {{
    left: 145%;
}}

.domain-card {{
    position: relative;
    overflow: hidden;
    background: linear-gradient(155deg, rgba(18, 29, 58, 0.78), rgba(8, 13, 30, 0.90));
    border: 1px solid rgba(255, 255, 255, 0.09);
    border-bottom: 2px solid rgba(15, 23, 42, 0.95);
    border-radius: 18px;
    padding: 1.05rem;
    min-height: 122px;
    box-shadow: 0 16px 34px -12px rgba(0, 0, 0, 0.72), inset 0 1px 0 rgba(255, 255, 255, 0.10);
    transition: transform 0.22s ease, border-color 0.22s ease, box-shadow 0.22s ease;
}}

.domain-card.selected {{
    background: linear-gradient(155deg, rgba(24, 44, 92, 0.9), rgba(15, 24, 54, 0.95));
    border-color: rgba(34, 211, 238, 0.68);
    border-bottom-color: rgba(59, 130, 246, 0.7);
    box-shadow:
        0 20px 44px -12px rgba(34, 211, 238, 0.28),
        inset 0 1px 0 rgba(255, 255, 255, 0.22);
}}

.domain-card:hover {{
    transform: translateY(-4px);
    border-color: rgba(34, 211, 238, 0.45);
}}

.icon-plinth {{
    width: 44px;
    height: 44px;
    border-radius: 13px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    background: linear-gradient(145deg, rgba(59, 130, 246, 0.28), rgba(139, 92, 246, 0.22));
    border: 1px solid rgba(125, 211, 252, 0.30);
    border-bottom: 2px solid rgba(15, 23, 42, 0.85);
    box-shadow: 0 10px 20px -6px rgba(0, 0, 0, 0.6), inset 0 1px 0 rgba(255, 255, 255, 0.22);
}}

/* 3D Holographic Session Pass */
.pass-3d {{
    background: linear-gradient(145deg, rgba(24, 41, 84, 0.84), rgba(10, 16, 36, 0.94));
    border: 1px solid rgba(56, 189, 248, 0.34);
    border-bottom: 3px solid rgba(59, 130, 246, 0.44);
    border-radius: 22px;
    padding: 1.4rem;
    box-shadow:
        0 26px 54px -14px rgba(0, 0, 0, 0.82),
        0 0 36px rgba(37, 99, 235, 0.16),
        inset 0 1px 0 rgba(255, 255, 255, 0.2);
    transform: perspective(1000px) rotateY(-3deg) rotateX(2deg);
    transition: transform 0.3s ease;
}}

.pass-3d:hover {{
    transform: perspective(1000px) rotateY(0deg) rotateX(0deg) translateY(-4px);
}}

.pass-grid {{
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 0.7rem;
    margin: 1rem 0;
}}

.pass-cell {{
    background: rgba(6, 10, 24, 0.72);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 13px;
    padding: 0.72rem 0.85rem;
    box-shadow: inset 0 3px 8px rgba(0, 0, 0, 0.55);
}}

/* Stepper & Question Box */
.step-rail {{
    display: flex;
    flex-wrap: wrap;
    gap: 0.45rem;
    margin: 0.35rem 0 0.95rem;
}}

.step-node {{
    display: inline-flex;
    align-items: center;
    gap: 0.32rem;
    padding: 0.34rem 0.72rem;
    border-radius: 10px;
    font-family: 'Space Grotesk', sans-serif;
    font-size: 0.76rem;
    font-weight: 700;
    border: 1px solid rgba(255, 255, 255, 0.09);
    background: rgba(12, 19, 39, 0.72);
    color: #8295b9;
}}

.step-node.done {{
    background: rgba(16, 185, 129, 0.18);
    border-color: rgba(52, 211, 153, 0.48);
    color: #a7f3d0;
}}

.step-node.active {{
    background: linear-gradient(120deg, #2563eb, #7c3aed);
    border-color: rgba(34, 211, 238, 0.7);
    color: #ffffff;
    box-shadow: 0 8px 20px rgba(37, 99, 235, 0.38);
}}

.question-box {{
    background: linear-gradient(145deg, rgba(24, 41, 84, 0.78), rgba(10, 17, 38, 0.90));
    border: 1px solid rgba(56, 189, 248, 0.28);
    border-bottom: 3px solid rgba(59, 130, 246, 0.36);
    border-radius: 20px;
    padding: 1.4rem 1.5rem;
    margin: 0.5rem 0 1rem;
    box-shadow: 0 22px 46px -14px rgba(0, 0, 0, 0.78), inset 0 1px 0 rgba(255, 255, 255, 0.16);
}}

.hint-chip {{
    display: inline-block;
    font-size: 0.74rem;
    padding: 0.24rem 0.62rem;
    margin: 0.5rem 0.4rem 0 0;
    border-radius: 999px;
    background: rgba(34, 211, 238, 0.10);
    border: 1px solid rgba(34, 211, 238, 0.24);
    color: #a5f3fc;
}}

/* 3D Progress Bar HTML Widget */
.bar3d-wrap {{
    margin: 0.65rem 0;
}}
.bar3d-meta {{
    display: flex;
    justify-content: space-between;
    font-size: 0.82rem;
    margin-bottom: 0.35rem;
}}
.bar3d-track {{
    height: 11px;
    border-radius: 999px;
    background: #060a17;
    border: 1px solid rgba(255, 255, 255, 0.08);
    box-shadow: inset 0 3px 7px rgba(0, 0, 0, 0.72);
    padding: 2px;
    overflow: hidden;
}}
.bar3d-fill {{
    height: 100%;
    border-radius: 999px;
    box-shadow: 0 0 14px rgba(34, 211, 238, 0.45), inset 0 1px 0 rgba(255, 255, 255, 0.42);
}}

/* Tactile 3D Buttons */
.stButton > button, .stDownloadButton > button {{
    border: 1px solid rgba(125, 211, 252, 0.35) !important;
    border-bottom: 3px solid rgba(17, 24, 68, 0.95) !important;
    border-radius: 12px !important;
    color: #ffffff !important;
    background: linear-gradient(120deg, #2563eb 0%, #6d28d9 100%) !important;
    font-family: 'Space Grotesk', sans-serif !important;
    font-weight: 600 !important;
    min-height: 2.75rem !important;
    box-shadow:
        0 10px 24px -6px rgba(37, 99, 235, 0.42),
        inset 0 1px 0 rgba(255, 255, 255, 0.25) !important;
    transition: transform 0.16s ease, box-shadow 0.16s ease, filter 0.16s ease !important;
}}

.stButton > button:hover, .stDownloadButton > button:hover {{
    transform: translateY(-2px) !important;
    border-color: rgba(34, 211, 238, 0.72) !important;
    filter: brightness(1.09);
}}

.stButton > button:active, .stDownloadButton > button:active {{
    transform: translateY(2px) !important;
    border-bottom-width: 1px !important;
}}

section.main .stButton > button[kind="secondary"],
section.main .stButton > button[data-testid*="secondary"],
[data-testid="stMain"] .stButton > button[kind="secondary"],
[data-testid="stMain"] .stButton > button[data-testid*="secondary"] {{
    background: linear-gradient(155deg, rgba(20, 31, 62, 0.85), rgba(10, 16, 34, 0.92)) !important;
    border: 1px solid rgba(255, 255, 255, 0.13) !important;
    border-bottom: 3px solid rgba(4, 7, 18, 0.96) !important;
    box-shadow: 0 10px 22px -8px rgba(0, 0, 0, 0.72), inset 0 1px 0 rgba(255, 255, 255, 0.12) !important;
}}

section.main .stButton > button[kind="secondary"]:hover,
section.main .stButton > button[data-testid*="secondary"]:hover,
[data-testid="stMain"] .stButton > button[kind="secondary"]:hover,
[data-testid="stMain"] .stButton > button[data-testid*="secondary"]:hover {{
    border-color: rgba(34, 211, 238, 0.52) !important;
}}

/* Containers, Forms & Neumorphic Inputs */
[data-testid="stVerticalBlockBorderWrapper"],
[data-testid="stForm"] {{
    background: linear-gradient(155deg, rgba(16, 25, 52, 0.74), rgba(8, 13, 30, 0.86));
    border: 1px solid rgba(255, 255, 255, 0.09) !important;
    border-bottom: 2px solid rgba(59, 130, 246, 0.22) !important;
    border-radius: 20px !important;
    box-shadow: 0 20px 44px -14px rgba(0, 0, 0, 0.78), inset 0 1px 0 rgba(255, 255, 255, 0.10);
    backdrop-filter: blur(16px);
}}

.stTextInput input,
.stTextArea textarea,
.stSelectbox div[data-baseweb="select"] > div {{
    background: #060a17 !important;
    color: #f4f7ff !important;
    border: 1px solid rgba(255, 255, 255, 0.10) !important;
    border-radius: 13px !important;
    box-shadow: inset 0 3px 8px rgba(0, 0, 0, 0.65) !important;
}}

.stTextInput input:focus,
.stTextArea textarea:focus {{
    border-color: rgba(34, 211, 238, 0.65) !important;
    box-shadow: inset 0 3px 8px rgba(0, 0, 0, 0.65), 0 0 0 3px rgba(34, 211, 238, 0.14) !important;
}}

/* 3D Metric Cards */
[data-testid="stMetric"] {{
    position: relative;
    overflow: hidden;
    background: linear-gradient(155deg, rgba(19, 30, 62, 0.78), rgba(9, 14, 32, 0.88));
    border: 1px solid rgba(255, 255, 255, 0.09);
    border-bottom: 2px solid rgba(59, 130, 246, 0.25);
    padding: 1rem 1.15rem;
    border-radius: 18px;
    box-shadow: 0 18px 36px -12px rgba(0, 0, 0, 0.78), inset 0 1px 0 rgba(255, 255, 255, 0.12);
    transition: transform 0.22s ease, border-color 0.22s ease;
}}

[data-testid="stMetric"]:hover {{
    transform: translateY(-4px);
    border-color: rgba(34, 211, 238, 0.45);
}}

[data-testid="stMetric"]::before {{
    content: "";
    position: absolute;
    top: 0;
    left: 16px;
    right: 16px;
    height: 2px;
    border-radius: 999px;
    background: linear-gradient(90deg, #3b82f6, #22d3ee, #8b5cf6);
}}

/* Tabs & Expander */
[data-baseweb="tab-list"] {{
    gap: 0.4rem;
    background: rgba(8, 13, 28, 0.82);
    padding: 0.35rem;
    border-radius: 14px;
    border: 1px solid rgba(255, 255, 255, 0.08);
}}

[data-baseweb="tab"] {{
    border-radius: 10px !important;
    padding: 0.45rem 0.95rem !important;
    color: #9bb0d9 !important;
    font-weight: 600 !important;
}}

[aria-selected="true"][data-baseweb="tab"] {{
    background: linear-gradient(110deg, rgba(37, 99, 235, 0.44), rgba(109, 40, 217, 0.38)) !important;
    color: #ffffff !important;
    border: 1px solid rgba(34, 211, 238, 0.45) !important;
}}

[data-testid="stProgressBar"] > div > div {{
    background: linear-gradient(90deg, #3b82f6, #22d3ee, #a78bfa);
}}

[data-testid="stExpander"] {{
    border: 1px solid rgba(255, 255, 255, 0.09);
    border-radius: 16px;
    background: rgba(11, 18, 38, 0.65);
}}

hr {{ border-color: rgba(255, 255, 255, 0.08); }}
footer {{ visibility: hidden; }}
{motion_block}
</style>
"""


# ---------------------------------------------------------------------------
# Session State Defaults
# ---------------------------------------------------------------------------
DEFAULTS = {
    "page": "Landing",
    "student_name": "",
    "selected_domain": "Full Track",
    "difficulty": "Intermediate",
    "question_count": 4,
    "backend_mode": "Live Python Backend (Ollama Llama 3)",
    "reduced_motion": False,
    "agent": None,
    "session_questions": [],
    "question_index": 0,
    "question_started_ts": None,
    "session_started_ts": None,
    "current_evaluated": False,
    "eval_records": [],  # enriched UI records alongside agent.history
    "selected_eval_idx": -1,
    "interview_started": False,
    "interview_finished": False,
    "completed_reports": [],  # live reports generated in this browser session
    "selected_report_id": None,
}
for k, v in DEFAULTS.items():
    if k not in st.session_state:
        st.session_state[k] = v


SVGS = {
    "spark": '<svg width="20" height="20" viewBox="0 0 24 24" fill="none"><path d="M12 3l2.2 6.2L20.5 11l-6.3 2.2L12 19.5l-2.2-6.3L3.5 11l6.3-1.8L12 3Z" stroke="#22d3ee" stroke-width="1.8" stroke-linejoin="round"/></svg>',
    "brain": '<svg width="20" height="20" viewBox="0 0 24 24" fill="none"><path d="M9.5 4.5a3 3 0 0 0-3 3v.4A2.6 2.6 0 0 0 4.5 10.5c0 1 .56 1.87 1.38 2.31A2.8 2.8 0 0 0 7.5 18h2V4.5Zm5 0a3 3 0 0 1 3 3v.4a2.6 2.6 0 0 1 2 2.6c0 1-.56 1.87-1.38 2.31A2.8 2.8 0 0 1 16.5 18h-2V4.5Z" stroke="#38bdf8" stroke-width="1.7" stroke-linejoin="round"/></svg>',
    "chart": '<svg width="20" height="20" viewBox="0 0 24 24" fill="none"><path d="M4 19.5h16" stroke="#60a5fa" stroke-width="1.8" stroke-linecap="round"/><rect x="6" y="11" width="3" height="6" rx="1" fill="#3b82f6"/><rect x="10.8" y="7.5" width="3" height="9.5" rx="1" fill="#22d3ee"/><rect x="15.5" y="4.5" width="3" height="12.5" rx="1" fill="#a78bfa"/></svg>',
    "shield": '<svg width="20" height="20" viewBox="0 0 24 24" fill="none"><path d="M12 3.5l7 3v5.5c0 4.4-2.9 7.8-7 9-4.1-1.2-7-4.6-7-9V6.5l7-3Z" stroke="#a78bfa" stroke-width="1.7" stroke-linejoin="round"/><path d="M9 12l2 2 4-4" stroke="#22d3ee" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>',
}


# ---------------------------------------------------------------------------
# Pure Utility & Evaluation Parsing Helpers
# ---------------------------------------------------------------------------
def go(page: str) -> None:
    st.session_state.page = page


def clear_answer_widgets() -> None:
    for key in [k for k in st.session_state.keys() if k.startswith("ans_box_")]:
        del st.session_state[key]


def get_tier(score: float, max_val: float = 10.0) -> tuple[str, str, str]:
    ratio = score / max_val if max_val else 0
    if ratio >= 0.8:
        return "Excellent", "#34d399", "rgba(52, 211, 153, 0.38)"
    if ratio >= 0.6:
        return "Strong", "#22d3ee", "rgba(34, 211, 238, 0.36)"
    if ratio >= 0.4:
        return "Average", "#fbbf24", "rgba(251, 191, 36, 0.34)"
    return "Needs Focus", "#fb7185", "rgba(251, 113, 133, 0.34)"


def parse_evaluation_sections(raw_text: str) -> dict[str, str]:
    if not raw_text:
        return {}
    names = r"(Score|Evaluation|Missing Points|Improved Answer|Interview Suggestion)"
    pattern = re.compile(
        rf"(?:^|\n)\s*(?:(?:#{{1,4}}\s*{names}\s*:?)|(?:\*\*{names}(?:\s*:\s*\*\*|\*\*\s*:?))|(?:{names}\s*:))[ \t]*",
        re.IGNORECASE,
    )
    matches = list(pattern.finditer(raw_text))
    if not matches:
        return {}
    out: dict[str, str] = {}
    for idx, m in enumerate(matches):
        raw_key = m.group(1) or m.group(2) or m.group(3)
        key = raw_key.strip().title()
        start = m.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(raw_text)
        body = raw_text[start:end].strip()
        if body:
            out[key] = body
    return out


def build_questions_for_session(domain_id: str, difficulty: str, count: int) -> list[dict]:
    """Build session questions anchored in questions.py, supplementing if count exceeds single backend topic."""
    backend_items = [
        {
            "topic": q.get("topic", "General"),
            "difficulty": difficulty,
            "question": q.get("question", ""),
            "source": "questions.py",
        }
        for q in questions
    ]
    if domain_id == "Full Track":
        pool = backend_items
        if count > len(pool):
            seen = {x["question"] for x in pool}
            extra = [
                {**p, "source": "preview"}
                for p in PREVIEW_SUPPLEMENT_QUESTIONS
                if p["question"] not in seen
            ]
            pool = pool + extra
        return pool[:count]

    domain_cfg = DOMAIN_BY_ID.get(domain_id)
    target_topic = domain_cfg["backend_topic"] if domain_cfg else domain_id
    primary = [q for q in backend_items if q["topic"] == target_topic]
    supplements = [
        {**p, "source": "preview"}
        for p in PREVIEW_SUPPLEMENT_QUESTIONS
        if p["topic"] == target_topic
    ]
    # Order supplements with matching difficulty first
    sup_pref = [s for s in supplements if s["difficulty"] == difficulty]
    sup_rest = [s for s in supplements if s["difficulty"] != difficulty]
    combined = primary + sup_pref + sup_rest
    return combined[: max(1, min(count, len(combined)))]


def preview_evaluate_locally(topic: str, question: str, answer: str) -> tuple[str, int]:
    """Offline preview evaluator simulating the exact Llama 3 output contract."""
    words = [w for w in answer.strip().split() if w]
    n_words = len(words)
    lower = answer.lower()
    keywords = {
        "Python": ["mutable", "immutable", "hash", "tuple", "set", "list", "o(1)", "memory"],
        "OOP": ["encapsulation", "inheritance", "polymorphism", "abstraction", "class", "interface"],
        "Machine Learning": ["labeled", "unlabeled", "regression", "clustering", "overfit", "feature"],
        "Deep Learning": ["non-linear", "relu", "sigmoid", "gradient", "layer", "activation"],
        "Transformer": ["query", "key", "value", "softmax", "attention", "parallel", "scale"],
        "LLM": ["token", "transformer", "pretrain", "fine-tun", "context", "parameter"],
        "RAG": ["retriev", "vector", "embedding", "chunk", "ground", "hallucinat"],
        "AI Agent": ["tool", "plan", "memory", "loop", "autonom", "observ", "action"],
    }.get(topic, [])
    hits = sum(1 for kw in keywords if kw in lower)
    score = max(3, min(10, 2 + (3 if n_words >= 35 else 2 if n_words >= 16 else 1) + min(4, hits) + (1 if "." in answer else 0)))

    eval_line = (
        "Strong and technically accurate explanation."
        if score >= 8
        else "Partially correct answer with good intuition; expand technical specifics."
        if score >= 6
        else "Brief answer; include core definitions, mechanism, and an example."
    )
    missing = (
        f"- Explicitly reference key {topic} concepts ({', '.join(keywords[:3]) if keywords else 'complexity & edge cases'})."
        if hits < 3
        else "- Mention one concrete production trade-off or failure scenario."
    )
    improved = (
        f"When answering '{question}', begin with a concise 1-sentence definition, walk through the "
        f"underlying mechanism in {topic}, and conclude with a practical real-world example."
    )
    suggestion = "Structure answers as Definition -> Mechanism -> Concrete Example -> Trade-off."

    raw = (
        f"Score: {score}/10\n\n"
        f"Evaluation:\n{eval_line}\n\n"
        f"Missing Points:\n{missing}\n\n"
        f"Improved Answer:\n{improved}\n\n"
        f"Interview Suggestion:\n{suggestion}"
    )
    return raw, score


def enrich_evaluation_record(
    topic: str,
    question: str,
    answer: str,
    raw_eval: str,
    score: int,
    elapsed_seconds: int,
) -> dict:
    sections = parse_evaluation_sections(raw_eval)
    words = len([w for w in answer.strip().split() if w])
    base_pct = int((score / 10.0) * 100)
    accuracy = max(25, min(98, base_pct + (3 if words >= 25 else -2)))
    clarity = max(25, min(98, base_pct + (4 if "." in answer else -3)))
    comm = max(25, min(98, base_pct + (5 if words >= 20 else -4)))

    eval_summary = sections.get("Evaluation", raw_eval)
    missing_raw = sections.get("Missing Points", "Add deeper architectural trade-offs and edge cases.")
    improvements = [
        line.lstrip("-*• ").strip()
        for line in missing_raw.splitlines()
        if line.strip()
    ] or [missing_raw]
    ideal = sections.get(
        "Improved Answer",
        "Provide a clear definition, walk through internal mechanics, and close with an example.",
    )
    tip = sections.get(
        "Interview Suggestion",
        "Keep answers concise and anchored in concrete engineering trade-offs.",
    )

    return {
        "topic": topic,
        "question": question,
        "answer": answer,
        "score": int(score),
        "accuracy": accuracy,
        "clarity": clarity,
        "communication": comm,
        "strengths": [eval_summary],
        "improvements": improvements,
        "ideal_answer": ideal,
        "suggestion": tip,
        "raw": raw_eval,
        "elapsed_seconds": elapsed_seconds,
        "is_sample": False,
    }


def complete_and_save_report() -> None:
    """Finalize current interview session using MockInterviewAgent + save_report."""
    agent = st.session_state.agent
    if not agent or not agent.history or st.session_state.interview_finished:
        return

    report_text = agent.generate_final_report()
    saved_path = save_report(st.session_state.student_name or "Candidate", report_text)
    total_q = len(agent.history)
    avg = agent.total_score / total_q if total_q else 0.0
    tier, _, _ = get_tier(avg, 10.0)
    topic_label = (
        "Full Track (8 Domains)"
        if st.session_state.selected_domain == "Full Track"
        else st.session_state.selected_domain
    )
    report_obj = {
        "id": f"live-{int(time.time())}",
        "candidate_name": st.session_state.student_name or "Candidate",
        "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "topic": topic_label,
        "difficulty": st.session_state.difficulty,
        "total_questions": total_q,
        "total_score": agent.total_score,
        "max_score": total_q * 10,
        "average_score": round(avg, 2),
        "summary": f"{tier} performance across {total_q} evaluated question(s).",
        "filename": Path(saved_path).name,
        "report_text": report_text,
        "is_sample": False,
    }
    st.session_state.completed_reports.insert(0, report_obj)
    st.session_state.selected_report_id = report_obj["id"]
    st.session_state.interview_finished = True


def start_new_session(candidate_name: str, domain_id: str, difficulty: str, count: int) -> None:
    clear_answer_widgets()
    selected = build_questions_for_session(domain_id, difficulty, count)
    clean_name = candidate_name.strip() or "Candidate"
    st.session_state.student_name = clean_name
    st.session_state.selected_domain = domain_id
    st.session_state.difficulty = difficulty
    st.session_state.question_count = len(selected)
    st.session_state.agent = MockInterviewAgent(clean_name)
    st.session_state.session_questions = selected
    st.session_state.question_index = 0
    st.session_state.question_started_ts = time.time()
    st.session_state.session_started_ts = time.time()
    st.session_state.current_evaluated = False
    st.session_state.eval_records = []
    st.session_state.selected_eval_idx = -1
    st.session_state.interview_started = True
    st.session_state.interview_finished = False
    go("Mock Interview")


# ---------------------------------------------------------------------------
# Interactive 3D HTML5 Canvas Components (Zero external deps)
# ---------------------------------------------------------------------------
def render_3d_hero_canvas(total_questions: int) -> None:
    """Interactive 60fps 3D holographic neural sphere + orbiting domain nodes."""
    payload = json.dumps(
        [{"id": d["id"], "short": d["short"], "tagline": d["tagline"], "color": d["color"]} for d in DOMAINS]
    )
    html_code = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  * {{ box-sizing: border-box; user-select: none; -webkit-user-select: none; }}
  html, body {{
    margin: 0; padding: 0; width: 100%; height: 100%;
    background: transparent; overflow: hidden;
    font-family: -apple-system, BlinkMacSystemFont, 'Inter', sans-serif;
    color: #f1f5ff;
  }}
  .shell {{
    position: relative;
    width: 100%;
    height: 468px;
    border-radius: 24px;
    overflow: hidden;
    background:
      radial-gradient(circle at 50% 42%, rgba(59, 130, 246, 0.24), transparent 58%),
      radial-gradient(circle at 82% 18%, rgba(139, 92, 246, 0.22), transparent 46%),
      linear-gradient(155deg, rgba(13, 21, 46, 0.94), rgba(5, 8, 20, 0.98));
    border: 1px solid rgba(56, 189, 248, 0.26);
    border-bottom: 3px solid rgba(59, 130, 246, 0.34);
    box-shadow: 0 28px 60px -14px rgba(0, 0, 0, 0.85), inset 0 1px 0 rgba(255, 255, 255, 0.16);
    cursor: grab;
  }}
  .shell:active {{ cursor: grabbing; }}
  canvas {{ display: block; width: 100%; height: 100%; }}
  .hud-top {{
    position: absolute; top: 14px; left: 14px; right: 14px;
    display: flex; justify-content: space-between; align-items: center; gap: 8px;
    pointer-events: none;
  }}
  .hud-pill {{
    display: inline-flex; align-items: center; gap: 7px;
    padding: 6px 11px; border-radius: 999px;
    background: rgba(6, 10, 26, 0.78);
    border: 1px solid rgba(148, 184, 255, 0.2);
    backdrop-filter: blur(10px);
    font-size: 11px; font-weight: 700; letter-spacing: 0.08em; color: #bae6fd;
    text-transform: uppercase;
  }}
  .dot {{ width: 7px; height: 7px; border-radius: 50%; background: #22d3ee; box-shadow: 0 0 10px #22d3ee; }}
  .mode-bar {{
    pointer-events: auto;
    display: inline-flex; gap: 4px; padding: 4px; border-radius: 999px;
    background: rgba(6, 10, 26, 0.82); border: 1px solid rgba(255, 255, 255, 0.12);
    backdrop-filter: blur(10px);
  }}
  .mode-btn {{
    border: none; background: transparent; color: #94a3b8;
    font-size: 11px; font-weight: 700; padding: 5px 10px; border-radius: 999px; cursor: pointer;
    transition: all 0.16s ease;
  }}
  .mode-btn:hover {{ color: #fff; }}
  .mode-btn.active {{
    background: linear-gradient(110deg, #2563eb, #7c3aed);
    color: #fff; box-shadow: 0 4px 14px rgba(37, 99, 235, 0.48);
  }}
  .hud-bottom {{
    position: absolute; left: 14px; right: 14px; bottom: 14px;
    display: flex; justify-content: space-between; align-items: flex-end; gap: 10px;
    pointer-events: none;
  }}
  .hud-card {{
    background: rgba(6, 10, 26, 0.84);
    border: 1px solid rgba(255, 255, 255, 0.12);
    border-radius: 15px; padding: 9px 13px; backdrop-filter: blur(12px);
    max-width: 72%;
  }}
  .hud-kicker {{ font-size: 10px; font-weight: 700; letter-spacing: 0.12em; color: #22d3ee; text-transform: uppercase; }}
  .hud-title {{ font-size: 13px; font-weight: 700; color: #fff; margin-top: 2px; }}
  .hud-sub {{ font-size: 11px; color: #94a3b8; margin-top: 2px; line-height: 1.35; }}
  .hud-stat {{
    background: rgba(6, 10, 26, 0.84);
    border: 1px solid rgba(34, 211, 238, 0.28);
    border-radius: 15px; padding: 8px 12px; text-align: right; backdrop-filter: blur(12px);
  }}
  .hud-stat b {{ display: block; font-size: 14px; color: #22d3ee; }}
  .hud-stat span {{ font-size: 10px; color: #94a3b8; text-transform: uppercase; }}
</style>
</head>
<body>
  <div class="shell" id="shell">
    <canvas id="c"></canvas>
    <div class="hud-top">
      <div class="hud-pill"><span class="dot"></span><span>Holographic AI Coach</span></div>
      <div class="mode-bar">
        <button class="mode-btn active" data-mode="orb">Neural Orb</button>
        <button class="mode-btn" data-mode="cube">Tesseract</button>
        <button class="mode-btn" data-mode="helix">Helix</button>
      </div>
    </div>
    <div class="hud-bottom">
      <div class="hud-card">
        <div class="hud-kicker" id="kicker">3D Interactive Workspace</div>
        <div class="hud-title" id="title">Drag to orbit · Hover domain nodes</div>
        <div class="hud-sub" id="sub">Mapped to {total_questions} Python backend prompts &amp; Llama 3 evaluation.</div>
      </div>
      <div class="hud-stat">
        <b>8 Domains</b>
        <span>Drag 360°</span>
      </div>
    </div>
  </div>
<script>
(function() {{
  const domains = {payload};
  const shell = document.getElementById('shell');
  const canvas = document.getElementById('c');
  const ctx = canvas.getContext('2d');
  const kickerEl = document.getElementById('kicker');
  const titleEl = document.getElementById('title');
  const subEl = document.getElementById('sub');
  const reduced = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  let w = 600, h = 468, dpr = 1;
  let mode = 'orb';
  let rotX = 0.25, rotY = 0.4, velX = 0, velY = 0;
  let dragging = false, downX = 0, downY = 0, lastX = 0, lastY = 0;
  let mx = 0, my = 0, hasPointer = false;
  let hoveredIdx = -1, selectedIdx = -1, t = 0;

  function resize() {{
    const r = shell.getBoundingClientRect();
    w = Math.max(260, r.width);
    h = Math.max(300, r.height);
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.round(w * dpr);
    canvas.height = Math.round(h * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }}
  resize();
  window.addEventListener('resize', resize);

  // Geodesic Sphere
  const orbPts = [], orbEdges = [];
  const N = 56, R = 104, ga = Math.PI * (3 - Math.sqrt(5));
  for (let i = 0; i < N; i++) {{
    const y = 1 - (i / (N - 1)) * 2;
    const rad = Math.sqrt(Math.max(0, 1 - y * y));
    const th = ga * i;
    orbPts.push([Math.cos(th) * rad * R, y * R, Math.sin(th) * rad * R]);
  }}
  for (let i = 0; i < N; i++) {{
    for (let j = i + 1; j < N; j++) {{
      if (Math.hypot(orbPts[i][0]-orbPts[j][0], orbPts[i][1]-orbPts[j][1], orbPts[i][2]-orbPts[j][2]) < R * 0.72) {{
        orbEdges.push([i, j]);
      }}
    }}
  }}

  // Tesseract
  const cubePts = [], cubeEdges = [];
  [52, 102].forEach((s, layer) => {{
    for (let xi = -1; xi <= 1; xi += 2)
      for (let yi = -1; yi <= 1; yi += 2)
        for (let zi = -1; zi <= 1; zi += 2)
          cubePts.push([xi * s, yi * s, zi * s]);
    const b = layer * 8;
    for (let a = 0; a < 8; a++)
      for (let c = a + 1; c < 8; c++)
        if ([1, 2, 4].includes(a ^ c)) cubeEdges.push([b + a, b + c]);
  }});
  for (let a = 0; a < 8; a++) cubeEdges.push([a, a + 8]);

  // Helix
  const helixPts = [], helixEdges = [];
  for (let i = 0; i < 20; i++) {{
    const u = (i / 19) * 2 - 1, ang = u * Math.PI * 2.3, y = u * 112, rad = 66;
    helixPts.push([Math.cos(ang)*rad, y, Math.sin(ang)*rad]);
    helixPts.push([Math.cos(ang+Math.PI)*rad, y, Math.sin(ang+Math.PI)*rad]);
    const b = i * 2;
    helixEdges.push([b, b + 1]);
    if (i > 0) {{ helixEdges.push([b - 2, b]); helixEdges.push([b - 1, b + 1]); }}
  }}

  const sats = domains.map((d, idx) => ({{
    ...d, idx,
    baseAng: (idx / domains.length) * Math.PI * 2,
    tilt: (idx % 2 === 0 ? 1 : -1) * (0.28 + (idx % 3) * 0.16),
    orbitR: 152,
  }}));

  function project(x, y, z, cx, cy, rx, ry) {{
    const cy1 = Math.cos(ry), sy1 = Math.sin(ry), cx1 = Math.cos(rx), sx1 = Math.sin(rx);
    const x1 = x * cy1 - z * sy1, z1 = x * sy1 + z * cy1;
    const y2 = y * cx1 - z1 * sx1, z2 = y * sx1 + z1 * cx1;
    const s = 440 / (730 + z2);
    return {{ x: cx + x1 * s, y: cy + y2 * s, z: z2, s }};
  }}

  function setHud(idx) {{
    if (idx >= 0 && domains[idx]) {{
      const d = domains[idx];
      kickerEl.textContent = 'DOMAIN TRACK';
      titleEl.textContent = d.id;
      subEl.textContent = d.tagline;
    }} else {{
      kickerEl.textContent = '3D Interactive Workspace';
      titleEl.textContent = 'Drag to orbit · Hover domain nodes';
      subEl.textContent = 'Mapped to {total_questions} Python backend prompts & Llama 3 evaluation.';
    }}
  }}

  document.querySelectorAll('.mode-btn').forEach(btn => {{
    btn.addEventListener('click', (e) => {{
      e.stopPropagation();
      mode = btn.dataset.mode;
      document.querySelectorAll('.mode-btn').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
    }});
  }});

  shell.addEventListener('pointerdown', (e) => {{
    if (e.target.closest('button')) return;
    dragging = true; downX = e.clientX; downY = e.clientY; lastX = e.clientX; lastY = e.clientY;
    shell.setPointerCapture(e.pointerId);
  }});
  shell.addEventListener('pointermove', (e) => {{
    const r = shell.getBoundingClientRect();
    mx = e.clientX - r.left; my = e.clientY - r.top; hasPointer = true;
    if (dragging) {{
      velY = (e.clientX - lastX) * 0.008; velX = (e.clientY - lastY) * 0.008;
      rotY += velY; rotX = Math.max(-1.3, Math.min(1.3, rotX + velX));
      lastX = e.clientX; lastY = e.clientY;
    }}
  }});
  shell.addEventListener('pointerup', (e) => {{
    if (!dragging) return;
    dragging = false;
    if (hoveredIdx >= 0 && Math.hypot(e.clientX - downX, e.clientY - downY) < 6) {{
      selectedIdx = selectedIdx === hoveredIdx ? -1 : hoveredIdx;
      setHud(selectedIdx >= 0 ? selectedIdx : hoveredIdx);
    }}
    try {{ shell.releasePointerCapture(e.pointerId); }} catch (_) {{}}
  }});
  shell.addEventListener('pointerleave', () => {{ hasPointer = false; hoveredIdx = -1; setHud(selectedIdx); }});

  function draw() {{
    t += 0.016;
    if (!dragging) {{
      if (!reduced) rotY += 0.0052;
      rotY += velY; rotX = Math.max(-1.3, Math.min(1.3, rotX + velX));
      velX *= 0.93; velY *= 0.93;
    }}
    const cx = w * 0.5, cy = h * 0.46;
    const rx = rotX + (hasPointer && !dragging ? ((my - cy) / h) * 0.2 : 0);
    const ry = rotY + (hasPointer && !dragging ? ((mx - cx) / w) * 0.2 : 0);

    ctx.clearRect(0, 0, w, h);

    // Perspective floor grid
    const hy = h * 0.72, by = h + 16;
    ctx.strokeStyle = 'rgba(59, 130, 246, 0.14)';
    ctx.lineWidth = 1;
    for (let i = -7; i <= 7; i++) {{
      ctx.beginPath(); ctx.moveTo(cx + i * 24, hy); ctx.lineTo(cx + i * 96, by); ctx.stroke();
    }}
    for (let r = 0; r < 6; r++) {{
      const p = Math.pow(r / 5, 1.65), yy = hy + p * (by - hy);
      ctx.strokeStyle = 'rgba(34, 211, 238,' + (0.04 + p * 0.1).toFixed(3) + ')';
      ctx.beginPath(); ctx.moveTo(0, yy); ctx.lineTo(w, yy); ctx.stroke();
    }}

    // Plasma glow
    const glowR = 96 + Math.sin(t * 2) * 8;
    const g = ctx.createRadialGradient(cx, cy, 4, cx, cy, glowR);
    g.addColorStop(0, 'rgba(34, 211, 238, 0.42)');
    g.addColorStop(0.5, 'rgba(59, 130, 246, 0.18)');
    g.addColorStop(1, 'rgba(139, 92, 246, 0)');
    ctx.fillStyle = g;
    ctx.beginPath(); ctx.arc(cx, cy, glowR, 0, Math.PI * 2); ctx.fill();

    // Rings
    [{{ r: 128, tx: 0.9, tz: 0.25, c: 'rgba(34,211,238,0.24)', sp: 0.8 }},
     {{ r: 140, tx: -0.7, tz: -0.45, c: 'rgba(167,139,250,0.22)', sp: -0.6 }}].forEach((rg, ri) => {{
      const pts = [];
      for (let i = 0; i <= 48; i++) {{
        const a = (i / 48) * Math.PI * 2;
        const x = Math.cos(a)*rg.r, y = Math.sin(a)*rg.r*Math.sin(rg.tx), z = Math.sin(a)*rg.r*Math.cos(rg.tx);
        const cz = Math.cos(rg.tz), sz = Math.sin(rg.tz);
        pts.push(project(x*cz - y*sz, x*sz + y*cz, z, cx, cy, rx, ry));
      }}
      ctx.beginPath(); pts.forEach((p, i) => i ? ctx.lineTo(p.x, p.y) : ctx.moveTo(p.x, p.y));
      ctx.strokeStyle = rg.c; ctx.lineWidth = 1.2; ctx.stroke();
      const idx = Math.floor((((t * rg.sp * 0.4 + ri * 0.5) % 1) + 1) % 1 * 48);
      if (pts[idx]) {{
        ctx.beginPath(); ctx.arc(pts[idx].x, pts[idx].y, 3.2 * pts[idx].s, 0, Math.PI * 2);
        ctx.fillStyle = ri === 0 ? '#22d3ee' : '#a78bfa'; ctx.fill();
      }}
    }});

    const pts = mode === 'cube' ? cubePts : (mode === 'helix' ? helixPts : orbPts);
    const edges = mode === 'cube' ? cubeEdges : (mode === 'helix' ? helixEdges : orbEdges);
    const proj = pts.map(p => project(p[0], p[1], p[2], cx, cy, rx, ry));

    edges.map(([i, j]) => ({{ i, j, z: (proj[i].z + proj[j].z) * 0.5 }}))
      .sort((a, b) => b.z - a.z)
      .forEach(e => {{
        const d = Math.max(0.12, Math.min(0.95, 0.55 - e.z / 240));
        ctx.strokeStyle = mode === 'cube' ? 'rgba(96,165,250,' + (d*0.65).toFixed(2) + ')' : 'rgba(34,211,238,' + (d*0.46).toFixed(2) + ')';
        ctx.lineWidth = 0.8 + d * 0.9;
        ctx.beginPath(); ctx.moveTo(proj[e.i].x, proj[e.i].y); ctx.lineTo(proj[e.j].x, proj[e.j].y); ctx.stroke();
      }});

    proj.slice().sort((a, b) => b.z - a.z).forEach(p => {{
      const d = Math.max(0.2, Math.min(1, 0.62 - p.z / 220));
      ctx.beginPath(); ctx.arc(p.x, p.y, (1.6 + d * 1.9) * p.s, 0, Math.PI * 2);
      ctx.fillStyle = d > 0.65 ? 'rgba(34,211,238,0.92)' : 'rgba(147,197,253,0.5)'; ctx.fill();
    }});

    // Satellites
    const satProj = sats.map(s => {{
      const a = s.baseAng + t * 0.22;
      const p = project(Math.cos(a)*s.orbitR, Math.sin(a)*s.orbitR*Math.sin(s.tilt), Math.sin(a)*s.orbitR*Math.cos(s.tilt), cx, cy, rx, ry);
      return {{ ...s, p }};
    }}).sort((a, b) => b.p.z - a.p.z);

    let nextH = -1, bestD = 30;
    if (hasPointer) satProj.forEach(s => {{
      const d = Math.hypot(mx - s.p.x, my - s.p.y);
      if (d < bestD) {{ bestD = d; nextH = s.idx; }}
    }});
    if (nextH !== hoveredIdx) {{ hoveredIdx = nextH; setHud(hoveredIdx >= 0 ? hoveredIdx : selectedIdx); }}

    satProj.forEach(s => {{
      const p = s.p, focus = s.idx === hoveredIdx || s.idx === selectedIdx;
      const d = Math.max(0.28, Math.min(1, 0.68 - p.z / 300));
      if (focus) {{
        ctx.beginPath(); ctx.moveTo(cx, cy); ctx.lineTo(p.x, p.y);
        ctx.strokeStyle = 'rgba(34,211,238,0.68)'; ctx.lineWidth = 1.4; ctx.stroke();
      }}
      ctx.beginPath(); ctx.arc(p.x, p.y, focus ? 7 : 4.2 * p.s, 0, Math.PI * 2);
      ctx.fillStyle = focus ? '#22d3ee' : s.color; ctx.globalAlpha = focus ? 1 : d; ctx.fill(); ctx.globalAlpha = 1;

      ctx.font = (focus ? '700 11px' : '600 10px') + ' -apple-system, sans-serif';
      const tw = ctx.measureText(s.short).width, bx = p.x - tw/2 - 7, by = p.y - 23;
      ctx.fillStyle = focus ? 'rgba(15, 34, 74, 0.94)' : 'rgba(6, 10, 24,' + (d*0.82).toFixed(2) + ')';
      ctx.strokeStyle = focus ? '#22d3ee' : 'rgba(148,184,255,' + (d*0.3).toFixed(2) + ')';
      ctx.lineWidth = 1; ctx.beginPath();
      if (ctx.roundRect) ctx.roundRect(bx, by, tw + 14, 17, 8); else ctx.rect(bx, by, tw + 14, 17);
      ctx.fill(); ctx.stroke();
      ctx.fillStyle = focus ? '#fff' : 'rgba(226, 232, 240,' + Math.max(0.5, d).toFixed(2) + ')';
      ctx.fillText(s.short, p.x - tw/2, by + 12);
    }});

    requestAnimationFrame(draw);
  }}
  requestAnimationFrame(draw);
}})();
</script>
</body>
</html>"""
    components.html(html_code, height=476, scrolling=False)


def render_3d_interviewer_avatar(status: str, start_epoch_ms: int, q_start_epoch_ms: int) -> None:
    """Render 3D animated AI Interviewer Avatar + smooth real-time JS timer (zero Python reruns)."""
    status_safe = html.escape(status)
    avatar_html = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  * {{ box-sizing: border-box; user-select: none; }}
  html, body {{
    margin: 0; padding: 0; width: 100%; height: 100%;
    background: transparent; overflow: hidden;
    font-family: -apple-system, BlinkMacSystemFont, 'Inter', sans-serif;
    color: #f1f5ff;
  }}
  .panel {{
    position: relative;
    width: 100%;
    height: 368px;
    border-radius: 22px;
    overflow: hidden;
    background:
      radial-gradient(circle at 50% 42%, rgba(34, 211, 238, 0.16), transparent 60%),
      linear-gradient(155deg, rgba(16, 26, 54, 0.92), rgba(7, 11, 24, 0.98));
    border: 1px solid rgba(56, 189, 248, 0.24);
    border-bottom: 3px solid rgba(59, 130, 246, 0.34);
    box-shadow: 0 24px 48px -14px rgba(0, 0, 0, 0.82), inset 0 1px 0 rgba(255, 255, 255, 0.14);
  }}
  canvas {{ display: block; width: 100%; height: 100%; }}
  .top-row {{
    position: absolute; top: 14px; left: 14px; right: 14px;
    display: flex; justify-content: space-between; align-items: center;
  }}
  .badge {{
    display: inline-flex; align-items: center; gap: 6px;
    padding: 5px 10px; border-radius: 999px;
    background: rgba(6, 10, 24, 0.8); border: 1px solid rgba(255, 255, 255, 0.12);
    font-size: 11px; font-weight: 700; color: #bae6fd; letter-spacing: 0.08em;
  }}
  .dot {{ width: 7px; height: 7px; border-radius: 50%; background: #34d399; box-shadow: 0 0 10px #34d399; }}
  .bottom-box {{
    position: absolute; left: 14px; right: 14px; bottom: 14px;
    display: grid; grid-template-columns: 1fr 1fr; gap: 8px;
  }}
  .timer-cell {{
    background: rgba(5, 9, 22, 0.85);
    border: 1px solid rgba(255, 255, 255, 0.1);
    border-radius: 14px; padding: 8px 11px;
    backdrop-filter: blur(10px);
  }}
  .t-label {{ font-size: 10px; color: #94a3b8; letter-spacing: 0.1em; text-transform: uppercase; font-weight: 700; }}
  .t-val {{ font-size: 18px; font-weight: 700; color: #22d3ee; font-variant-numeric: tabular-nums; margin-top: 2px; }}
</style>
</head>
<body>
  <div class="panel">
    <canvas id="av"></canvas>
    <div class="top-row">
      <div class="badge"><span class="dot"></span><span>AI INTERVIEWER</span></div>
      <div class="badge" style="color:#c4b5fd">{status_safe}</div>
    </div>
    <div class="bottom-box">
      <div class="timer-cell">
        <div class="t-label">Question Timer</div>
        <div class="t-val" id="qTimer">00:00</div>
      </div>
      <div class="timer-cell">
        <div class="t-label">Session Elapsed</div>
        <div class="t-val" id="sTimer" style="color:#a78bfa">00:00</div>
      </div>
    </div>
  </div>
<script>
(function() {{
  const canvas = document.getElementById('av');
  const ctx = canvas.getContext('2d');
  const qEl = document.getElementById('qTimer');
  const sEl = document.getElementById('sTimer');
  const qStart = {q_start_epoch_ms};
  const sStart = {start_epoch_ms};
  const reduced = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  let w = 320, h = 368, dpr = 1, t = 0;
  function resize() {{
    const r = canvas.parentElement.getBoundingClientRect();
    w = Math.max(240, r.width);
    h = Math.max(260, r.height);
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.round(w * dpr);
    canvas.height = Math.round(h * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }}
  resize();
  window.addEventListener('resize', resize);

  function fmt(ms) {{
    const sec = Math.max(0, Math.floor(ms / 1000));
    const m = String(Math.floor(sec / 60)).padStart(2, '0');
    const s = String(sec % 60).padStart(2, '0');
    return m + ':' + s;
  }}

  function updateTimers() {{
    const now = Date.now();
    qEl.textContent = fmt(now - qStart);
    sEl.textContent = fmt(now - sStart);
  }}
  updateTimers();
  setInterval(updateTimers, 1000);

  function project(x, y, z, cx, cy, rx, ry) {{
    const cy1 = Math.cos(ry), sy1 = Math.sin(ry), cx1 = Math.cos(rx), sx1 = Math.sin(rx);
    const x1 = x*cy1 - z*sy1, z1 = x*sy1 + z*cy1;
    const y2 = y*cx1 - z1*sx1, z2 = y*sx1 + z1*cx1;
    const s = 360 / (580 + z2);
    return {{ x: cx + x1*s, y: cy + y2*s, z: z2, s }};
  }}

  const pts = [];
  for (let i = 0; i < 42; i++) {{
    const y = 1 - (i / 41) * 2, rad = Math.sqrt(Math.max(0, 1 - y*y)), th = Math.PI * (3 - Math.sqrt(5)) * i;
    pts.push([Math.cos(th)*rad*62, y*62, Math.sin(th)*rad*62]);
  }}

  function frame() {{
    t += reduced ? 0.004 : 0.02;
    ctx.clearRect(0, 0, w, h);
    const cx = w * 0.5, cy = h * 0.43;

    // Holographic glow core
    const rGlow = 72 + Math.sin(t * 2.1) * 6;
    const grad = ctx.createRadialGradient(cx, cy, 4, cx, cy, rGlow);
    grad.addColorStop(0, 'rgba(34, 211, 238, 0.55)');
    grad.addColorStop(0.5, 'rgba(59, 130, 246, 0.22)');
    grad.addColorStop(1, 'rgba(139, 92, 246, 0)');
    ctx.fillStyle = grad;
    ctx.beginPath(); ctx.arc(cx, cy, rGlow, 0, Math.PI * 2); ctx.fill();

    // Tilted AI halo rings
    [{{ r: 84, tilt: 0.95, rot: t * 0.7, col: 'rgba(34,211,238,0.45)' }},
     {{ r: 96, tilt: -0.75, rot: -t * 0.5, col: 'rgba(167,139,250,0.35)' }}].forEach(rg => {{
      ctx.beginPath();
      for (let i = 0; i <= 40; i++) {{
        const a = (i / 40) * Math.PI * 2;
        const p = project(Math.cos(a)*rg.r, Math.sin(a)*rg.r*Math.sin(rg.tilt), Math.sin(a)*rg.r*Math.cos(rg.tilt), cx, cy, 0.25, rg.rot);
        if (i === 0) ctx.moveTo(p.x, p.y); else ctx.lineTo(p.x, p.y);
      }}
      ctx.strokeStyle = rg.col; ctx.lineWidth = 1.4; ctx.stroke();
    }});

    // Rotating 3D lattice sphere
    const proj = pts.map(p => project(p[0], p[1], p[2], cx, cy, Math.sin(t * 0.5) * 0.25, t * 0.55));
    proj.sort((a, b) => b.z - a.z).forEach(p => {{
      const d = Math.max(0.2, Math.min(1, 0.65 - p.z / 140));
      ctx.beginPath(); ctx.arc(p.x, p.y, (1.5 + d * 1.8) * p.s, 0, Math.PI * 2);
      ctx.fillStyle = d > 0.6 ? '#22d3ee' : 'rgba(147, 197, 253, 0.55)'; ctx.fill();
    }});

    // Subtle voice waveform equalizer at base of avatar
    const bars = 18, bw = 4, gap = 5, startX = cx - (bars * (bw + gap)) / 2;
    const baseY = cy + 94;
    for (let i = 0; i < bars; i++) {{
      const amp = 5 + Math.abs(Math.sin(t * 2.8 + i * 0.55)) * 14;
      ctx.fillStyle = i % 2 === 0 ? 'rgba(34,211,238,0.65)' : 'rgba(167,139,250,0.65)';
      ctx.fillRect(startX + i * (bw + gap), baseY - amp / 2, bw, amp);
    }}

    requestAnimationFrame(frame);
  }}
  requestAnimationFrame(frame);
}})();
</script>
</body>
</html>"""
    components.html(avatar_html, height=378, scrolling=False)


def render_3d_analytics_charts(subject_rows: list[dict], trend_rows: list[dict]) -> None:
    """Render zero-dependency 3D extruded topic bars + smooth score improvement over time chart."""
    payload = json.dumps({"subjects": subject_rows, "trend": trend_rows})
    chart_html = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  * {{ box-sizing: border-box; user-select: none; }}
  html, body {{
    margin: 0; padding: 0; width: 100%; height: 100%;
    background: transparent; overflow: hidden;
    font-family: -apple-system, BlinkMacSystemFont, 'Inter', sans-serif;
    color: #f1f5ff;
  }}
  .deck {{
    position: relative; width: 100%; height: 356px;
    border-radius: 22px; overflow: hidden;
    background: linear-gradient(155deg, rgba(18, 29, 60, 0.88), rgba(7, 11, 24, 0.96));
    border: 1px solid rgba(255, 255, 255, 0.10);
    border-bottom: 3px solid rgba(59, 130, 246, 0.3);
    box-shadow: 0 22px 46px -14px rgba(0, 0, 0, 0.8), inset 0 1px 0 rgba(255, 255, 255, 0.12);
  }}
  canvas {{ width: 100%; height: 100%; display: block; }}
  .tip {{
    position: absolute; pointer-events: none; opacity: 0;
    transform: translate(-50%, -115%);
    background: rgba(6, 10, 24, 0.94); border: 1px solid rgba(34, 211, 238, 0.65);
    border-radius: 10px; padding: 6px 10px; font-size: 11px; white-space: nowrap;
    transition: opacity 0.14s ease;
  }}
</style>
</head>
<body>
  <div class="deck" id="deck">
    <canvas id="c"></canvas>
    <div class="tip" id="tip"></div>
  </div>
<script>
(function() {{
  const data = {payload};
  const deck = document.getElementById('deck');
  const canvas = document.getElementById('c');
  const ctx = canvas.getContext('2d');
  const tip = document.getElementById('tip');
  const reduced = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  let w = 860, h = 356, dpr = 1, anim = reduced ? 1 : 0, rafId = 0;
  let hoverBar = -1, hoverPt = -1, barHits = [], ptHits = [];

  function schedule() {{ if (!rafId) rafId = requestAnimationFrame(draw); }}
  function resize() {{
    const r = deck.getBoundingClientRect();
    w = Math.max(320, r.width); h = Math.max(280, r.height);
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    schedule();
  }}
  resize();
  window.addEventListener('resize', resize);

  function cols(s) {{
    if (s >= 8) return ['#34d399', '#10b981', '#047857'];
    if (s >= 6) return ['#22d3ee', '#3b82f6', '#1d4ed8'];
    if (s >= 4) return ['#fcd34d', '#f59e0b', '#b45309'];
    return ['#fda4af', '#f43f5e', '#be123c'];
  }}

  function bar3D(x, y, bw, bh, d, c, focus) {{
    const dx = d, dy = -d * 0.55;
    ctx.save();
    if (focus) {{ ctx.shadowColor = c[0]; ctx.shadowBlur = 16; }}
    const g = ctx.createLinearGradient(x, y, x, y + bh);
    g.addColorStop(0, c[0]); g.addColorStop(1, c[1]);
    ctx.fillStyle = g; ctx.fillRect(x, y, bw, bh);
    ctx.fillStyle = c[0];
    ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x+dx, y+dy); ctx.lineTo(x+bw+dx, y+dy); ctx.lineTo(x+bw, y); ctx.closePath(); ctx.fill();
    ctx.fillStyle = c[2];
    ctx.beginPath(); ctx.moveTo(x+bw, y); ctx.lineTo(x+bw+dx, y+dy); ctx.lineTo(x+bw+dx, y+bh+dy); ctx.lineTo(x+bw, y+bh); ctx.closePath(); ctx.fill();
    ctx.restore();
  }}

  deck.addEventListener('pointermove', (e) => {{
    const r = deck.getBoundingClientRect();
    const mx = e.clientX - r.left, my = e.clientY - r.top;
    const pb = hoverBar, pp = hoverPt;
    hoverBar = -1; hoverPt = -1;

    for (let i = 0; i < barHits.length; i++) {{
      const b = barHits[i];
      if (mx >= b.x - 4 && mx <= b.x + b.w + 14 && my >= b.top - 16 && my <= b.bottom + 12) {{ hoverBar = i; break; }}
    }}
    if (hoverBar < 0) {{
      for (let i = 0; i < ptHits.length; i++) {{
        if (Math.hypot(mx - ptHits[i].x, my - ptHits[i].y) < 18) {{ hoverPt = i; break; }}
      }}
    }}
    if (hoverBar >= 0) {{
      const s = data.subjects[hoverBar], b = barHits[hoverBar];
      tip.textContent = '';
      const a = document.createElement('strong'); a.textContent = s.topic;
      const br = document.createElement('br');
      const sp = document.createElement('span'); sp.textContent = 'Avg: ' + s.score.toFixed(1) + '/10'; sp.style.color = '#22d3ee';
      tip.append(a, br, sp);
      tip.style.left = Math.min(w - 75, Math.max(75, b.x + b.w / 2)) + 'px';
      tip.style.top = Math.max(46, b.top - 6) + 'px';
      tip.style.opacity = '1';
    }} else if (hoverPt >= 0) {{
      const p = data.trend[hoverPt], ph = ptHits[hoverPt];
      tip.textContent = '';
      const a = document.createElement('strong'); a.textContent = p.session + ' · ' + p.topic;
      const br = document.createElement('br');
      const sp = document.createElement('span'); sp.textContent = 'Score: ' + p.score.toFixed(1) + '/10'; sp.style.color = '#a78bfa';
      tip.append(a, br, sp);
      tip.style.left = Math.min(w - 85, Math.max(85, ph.x)) + 'px';
      tip.style.top = Math.max(46, ph.y - 8) + 'px';
      tip.style.opacity = '1';
    }} else {{
      tip.style.opacity = '0';
    }}
    if (hoverBar !== pb || hoverPt !== pp) schedule();
  }});
  deck.addEventListener('pointerleave', () => {{
    if (hoverBar !== -1 || hoverPt !== -1) {{ hoverBar = -1; hoverPt = -1; tip.style.opacity = '0'; schedule(); }}
  }});

  function draw() {{
    rafId = 0;
    if (anim < 1) anim = Math.min(1, anim + 0.05);
    const ease = 1 - Math.pow(1 - anim, 3);
    ctx.clearRect(0, 0, w, h);

    const splitX = w * 0.54;
    ctx.strokeStyle = 'rgba(255,255,255,0.08)';
    ctx.beginPath(); ctx.moveTo(splitX, 24); ctx.lineTo(splitX, h - 24); ctx.stroke();

    // Left: 3D Subject Performance Bars
    ctx.fillStyle = '#38bdf8'; ctx.font = '700 11px -apple-system, sans-serif';
    ctx.fillText('TOPIC-WISE 3D PERFORMANCE', 24, 30);

    const padL = 40, padR = 24, padT = 56, padB = 54;
    const plotW = splitX - padL - padR, plotH = h - padT - padB, baseY = padT + plotH;
    [0, 5, 10].forEach(v => {{
      const gy = baseY - (v / 10) * plotH;
      ctx.strokeStyle = 'rgba(255,255,255,0.08)';
      ctx.beginPath(); ctx.moveTo(padL, gy); ctx.lineTo(padL + plotW, gy); ctx.stroke();
      ctx.fillStyle = '#64748b'; ctx.font = '600 10px -apple-system, sans-serif';
      ctx.fillText(String(v), 18, gy + 3);
    }});

    barHits = [];
    const subs = data.subjects;
    const step = plotW / Math.max(1, subs.length);
    const bw = Math.max(14, Math.min(36, step * 0.52));
    const depth = Math.min(10, bw * 0.32);

    subs.forEach((s, i) => {{
      const bx = padL + i * step + (step - bw) * 0.5 - depth * 0.3;
      const bh = Math.max(4, (s.score / 10) * plotH * ease);
      const by = baseY - bh - (i === hoverBar ? 4 : 0);
      bar3D(bx, by, bw, bh, depth, cols(s.score), i === hoverBar);
      barHits.push({{ x: bx, top: by, bottom: baseY, w: bw }});

      const shortLbl = s.topic.length > 7 ? s.topic.slice(0, 6) + '.' : s.topic;
      ctx.fillStyle = i === hoverBar ? '#fff' : '#94a3b8';
      ctx.font = '600 10px -apple-system, sans-serif';
      const lw = ctx.measureText(shortLbl).width;
      ctx.fillText(shortLbl, bx + bw/2 - lw/2, baseY + 20);
    }});

    // Right: Score Improvement Over Time Area Chart
    const rx0 = splitX + 42, rxW = w - rx0 - 26;
    ctx.fillStyle = '#a78bfa'; ctx.font = '700 11px -apple-system, sans-serif';
    ctx.fillText('SCORE IMPROVEMENT OVER TIME', splitX + 24, 30);

    [0, 5, 10].forEach(v => {{
      const gy = baseY - (v / 10) * plotH;
      ctx.strokeStyle = 'rgba(255,255,255,0.08)';
      ctx.beginPath(); ctx.moveTo(rx0, gy); ctx.lineTo(rx0 + rxW, gy); ctx.stroke();
      ctx.fillStyle = '#64748b'; ctx.font = '600 10px -apple-system, sans-serif';
      ctx.fillText(String(v), splitX + 22, gy + 3);
    }});

    ptHits = [];
    const tr = data.trend;
    if (tr.length > 0) {{
      const coords = tr.map((pt, i) => ({{
        x: tr.length === 1 ? rx0 + rxW * 0.5 : rx0 + (i / (tr.length - 1)) * rxW,
        y: baseY - (pt.score / 10) * plotH * ease,
        pt
      }}));

      // Area gradient
      const ag = ctx.createLinearGradient(0, padT, 0, baseY);
      ag.addColorStop(0, 'rgba(34, 211, 238, 0.34)');
      ag.addColorStop(1, 'rgba(139, 92, 246, 0.02)');
      ctx.beginPath();
      coords.forEach((c, i) => i === 0 ? ctx.moveTo(c.x, c.y) : ctx.lineTo(c.x, c.y));
      ctx.lineTo(coords[coords.length - 1].x, baseY);
      ctx.lineTo(coords[0].x, baseY);
      ctx.closePath();
      ctx.fillStyle = ag;
      ctx.fill();

      // Line
      const lg = ctx.createLinearGradient(rx0, 0, rx0 + rxW, 0);
      lg.addColorStop(0, '#3b82f6'); lg.addColorStop(0.5, '#22d3ee'); lg.addColorStop(1, '#a78bfa');
      ctx.beginPath();
      coords.forEach((c, i) => i === 0 ? ctx.moveTo(c.x, c.y) : ctx.lineTo(c.x, c.y));
      ctx.strokeStyle = lg; ctx.lineWidth = 2.6; ctx.stroke();

      coords.forEach((c, i) => {{
        const focus = i === hoverPt;
        ctx.beginPath(); ctx.arc(c.x, c.y, focus ? 6.5 : 4.2, 0, Math.PI * 2);
        ctx.fillStyle = focus ? '#fff' : '#22d3ee'; ctx.fill();
        ctx.strokeStyle = '#070c1c'; ctx.lineWidth = 2; ctx.stroke();

        ctx.fillStyle = '#94a3b8'; ctx.font = '600 10px -apple-system, sans-serif';
        const lbl = c.pt.session;
        ctx.fillText(lbl, c.x - ctx.measureText(lbl).width / 2, baseY + 20);
        ptHits.push({{ x: c.x, y: c.y }});
      }});
    }}

    if (anim < 1) schedule();
  }}
  schedule();
}})();
</script>
</body>
</html>"""
    components.html(chart_html, height=368, scrolling=False)


def render_score_ring_html(score: float, max_val: float = 10.0, label: str = "OVERALL SCORE") -> None:
    clamped = max(0.0, min(max_val, score))
    tier, color, glow = get_tier(clamped, max_val)
    r = 54
    circ = 2 * 3.14159 * r
    offset = circ * (1 - clamped / max_val)
    score_str = f"{int(clamped)}" if float(clamped).is_integer() else f"{clamped:.1f}"
    st.markdown(
        f'<div class="glass-card" style="text-align:center;padding:1.25rem">'
        f'<div class="eyebrow" style="margin-bottom:.6rem">{html.escape(label)}</div>'
        f'<svg width="142" height="142" viewBox="0 0 142 142" style="filter:drop-shadow(0 0 18px {glow})">'
        f'<circle cx="71" cy="71" r="{r}" fill="none" stroke="rgba(255,255,255,0.09)" stroke-width="11"/>'
        f'<circle cx="71" cy="71" r="{r}" fill="none" stroke="{color}" stroke-width="11" '
        f'stroke-linecap="round" stroke-dasharray="{circ:.1f}" stroke-dashoffset="{offset:.1f}" '
        f'transform="rotate(-90 71 71)"/>'
        f'<text x="71" y="68" text-anchor="middle" fill="#ffffff" font-family="Space Grotesk,sans-serif" font-size="31" font-weight="700">{score_str}</text>'
        f'<text x="71" y="89" text-anchor="middle" fill="#94a3b8" font-family="Inter,sans-serif" font-size="11.5" font-weight="600">OUT OF {int(max_val)}</text>'
        f'</svg>'
        f'<div style="margin-top:.45rem"><span class="pill" style="border-color:{color};color:{color}">{tier}</span></div>'
        f'</div>',
        unsafe_allow_html=True,
    )


def render_3d_bar(label: str, pct: int, grad: str = "linear-gradient(90deg,#3b82f6,#22d3ee)") -> str:
    clamped = max(0, min(100, pct))
    return (
        f'<div class="bar3d-wrap">'
        f'<div class="bar3d-meta"><span>{html.escape(label)}</span>'
        f'<span style="color:#22d3ee;font-family:\'JetBrains Mono\',monospace;font-weight:700">{clamped}%</span></div>'
        f'<div class="bar3d-track"><div class="bar3d-fill" style="width:{clamped}%;background:{grad}"></div></div>'
        f'</div>'
    )


# ---------------------------------------------------------------------------
# Sidebar Navigation (Collapsible natively in Streamlit)
# ---------------------------------------------------------------------------
def render_sidebar(total_backend_q: int) -> None:
    with st.sidebar:
        st.markdown(
            '<div style="display:flex;align-items:center;gap:.75rem;margin-bottom:.35rem">'
            f'<div class="icon-plinth">{SVGS["spark"]}</div>'
            '<div>'
            '<div style="font-family:\'Space Grotesk\',sans-serif;font-weight:700;font-size:1.25rem;color:#fff;line-height:1.1">SmartHire</div>'
            '<div class="muted" style="font-size:.76rem">3D AI Interview Studio</div>'
            '</div>'
            '</div>',
            unsafe_allow_html=True,
        )
        if st.button("✦  Overview / Landing", key="nav_landing", use_container_width=True, type="secondary"):
            go("Landing")
            st.rerun()

        st.markdown('<div class="eyebrow" style="margin:.95rem 0 .45rem">WORKSPACE</div>', unsafe_allow_html=True)
        nav_items = [
            ("⌂", "Home"),
            ("⚙", "Interview Setup"),
            ("▣", "Mock Interview"),
            ("✦", "AI Evaluation"),
            ("▥", "Performance Analytics"),
            ("▤", "Interview Reports"),
            ("⚡", "Settings"),
        ]
        for icon, name in nav_items:
            active = st.session_state.page == name
            if st.button(
                f"{icon}   {name}",
                key=f"nav_{name}",
                use_container_width=True,
                type="primary" if active else "secondary",
            ):
                go(name)
                st.rerun()

        st.divider()
        if st.session_state.student_name:
            st.markdown(
                f'<span class="pill"><span class="pulse-dot" style="width:6px;height:6px"></span>'
                f'{html.escape(st.session_state.student_name)}</span>',
                unsafe_allow_html=True,
            )
            st.write("")

        if st.session_state.interview_started and st.session_state.agent:
            total = len(st.session_state.session_questions)
            done = len(st.session_state.agent.history)
            st.caption(f"Session Progress · {done}/{total}")
            st.progress(done / total if total else 0)
        else:
            mode_short = "Preview Mode" if "Preview" in st.session_state.backend_mode else "Live Llama 3"
            st.caption(f"{mode_short} · {total_backend_q} backend prompts")


# ---------------------------------------------------------------------------
# Page 1: Landing Page (Section 2)
# ---------------------------------------------------------------------------
def page_landing(total_backend_q: int) -> None:
    st.markdown(
        '<div class="top-nav-bar">'
        '<div style="display:flex;align-items:center;gap:.65rem">'
        f'<div class="icon-plinth" style="width:36px;height:36px;border-radius:10px">{SVGS["spark"]}</div>'
        '<span style="font-family:\'Space Grotesk\',sans-serif;font-weight:700;font-size:1.1rem;color:#fff">SmartHire</span>'
        '<span class="pill" style="font-size:.68rem;padding:.18rem .55rem">AI COACH</span>'
        '</div>'
        '<div class="muted" style="font-size:.84rem">Python · OOP · ML · Deep Learning · Transformers · LLMs · RAG · AI Agents</div>'
        '</div>',
        unsafe_allow_html=True,
    )

    left, right = st.columns([1.08, 1.0], gap="large")
    with left:
        st.markdown(
            '<div class="live-badge"><span class="pulse-dot"></span>3D AI-POWERED MOCK INTERVIEW PLATFORM</div>',
            unsafe_allow_html=True,
        )
        st.markdown(
            '<div class="hero-title">Master Your Next <span class="gradient-text">Interview with AI.</span></div>',
            unsafe_allow_html=True,
        )
        st.markdown(
            '<p class="muted" style="font-size:1.06rem;line-height:1.65;max-width:600px">'
            'Practice technical interviews, receive intelligent feedback, and improve your confidence '
            'with your personal AI interview coach.</p>',
            unsafe_allow_html=True,
        )
        c1, c2, _ = st.columns([1.35, 1.35, 0.7])
        if c1.button("Start Mock Interview →", use_container_width=True, key="land_start"):
            go("Interview Setup")
            st.rerun()
        if c2.button("Explore Dashboard", use_container_width=True, type="secondary", key="land_dash"):
            go("Home")
            st.rerun()

        st.write("")
        live_reports_count = len(st.session_state.completed_reports)
        live_q = sum(r["total_questions"] for r in st.session_state.completed_reports)
        total_interviews_stat = len(SAMPLE_REPORTS) + live_reports_count
        total_questions_stat = 35 + live_q
        avg_stat = (
            sum(r["average_score"] for r in st.session_state.completed_reports + SAMPLE_REPORTS)
            / max(1, len(st.session_state.completed_reports) + len(SAMPLE_REPORTS))
        )

        s1, s2, s3 = st.columns(3, gap="small")
        s1.metric("Interviews Completed", total_interviews_stat)
        s2.metric("Questions Practiced", total_questions_stat)
        s3.metric("Average Performance", f"{avg_stat:.1f}/10")

    with right:
        render_3d_hero_canvas(total_backend_q)

    st.write("")
    cols = st.columns(3, gap="medium")
    highlights = [
        (SVGS["brain"], "Llama 3 Answer Evaluation", "Connect directly to your local Python MockInterviewAgent & Ollama Llama 3 rubric engine."),
        (SVGS["chart"], "Multi-Dimensional Analytics", "Track accuracy, clarity, topic mastery, and score progression across every interview."),
        (SVGS["shield"], "Automated Text Reports", "Generate and download structured Marvellous SmartHire interview reports with one click."),
    ]
    for col, (svg, title, desc) in zip(cols, highlights):
        with col:
            st.markdown(
                f'<div class="glass-card">'
                f'<div class="icon-plinth">{svg}</div>'
                f'<h3 style="margin:.7rem 0 .35rem;font-size:1.12rem">{title}</h3>'
                f'<div class="muted" style="font-size:.92rem;line-height:1.55">{desc}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )


# ---------------------------------------------------------------------------
# Page 2: Dashboard / Home (Section 3)
# ---------------------------------------------------------------------------
def page_home() -> None:
    name_suffix = f", {html.escape(st.session_state.student_name)}" if st.session_state.student_name else ""
    st.markdown('<div class="eyebrow">WORKSPACE OVERVIEW</div>', unsafe_allow_html=True)
    st.markdown(f'<h1 style="margin:.2rem 0 .25rem">Welcome back{name_suffix}!</h1>', unsafe_allow_html=True)
    st.caption("Track your readiness across Python, Machine Learning, Deep Learning, LLMs, RAG, and AI Agents.")

    all_reports = st.session_state.completed_reports + SAMPLE_REPORTS
    total_interviews = len(all_reports)
    questions_practiced = sum(r["total_questions"] for r in all_reports) + 21
    avg_score = sum(r["average_score"] for r in all_reports) / max(1, len(all_reports))
    improvement_pct = 24.5 if not st.session_state.eval_records else round(min(48.0, 18.0 + avg_score * 2.1), 1)

    m1, m2, m3, m4 = st.columns(4, gap="medium")
    m1.metric("Total Interviews Completed", total_interviews, "+2 this week")
    m2.metric("Average Interview Score", f"{avg_score:.2f}/10", "+0.7 vs last week")
    m3.metric("Questions Practiced", questions_practiced, "8 technical tracks")
    m4.metric("Performance Improvement", f"+{improvement_pct}%", "Upward trend")

    st.write("")
    st.markdown("### Subject-wise Performance & Trajectory")
    render_3d_analytics_charts(SAMPLE_SUBJECT_SCORES, SAMPLE_TREND_HISTORY)

    st.write("")
    left, right = st.columns([1.1, 1.0], gap="large")
    with left:
        st.markdown("### Recent Interview Activity")
        for rep in all_reports[:3]:
            _, color, _ = get_tier(rep["average_score"], 10.0)
            tag = "LIVE SESSION" if not rep.get("is_sample") else "SAMPLE PREVIEW"
            st.markdown(
                f'<div class="glass-card" style="margin-bottom:.75rem;padding:1.05rem 1.2rem">'
                f'<div style="display:flex;justify-content:space-between;align-items:center;gap:.6rem">'
                f'<div>'
                f'<span class="eyebrow" style="font-size:.66rem">{tag} · {html.escape(rep["date"])}</span>'
                f'<div style="font-family:\'Space Grotesk\',sans-serif;font-weight:700;font-size:1.04rem;color:#fff;margin-top:.15rem">{html.escape(rep["topic"])}</div>'
                f'<div class="muted" style="font-size:.84rem;margin-top:.15rem">{html.escape(rep["summary"])}</div>'
                f'</div>'
                f'<span class="pill" style="border-color:{color};color:{color};white-space:nowrap">{rep["average_score"]:.1f}/10</span>'
                f'</div>'
                f'</div>',
                unsafe_allow_html=True,
            )

    with right:
        st.markdown("### Upcoming Practice Recommendations")
        recs = [
            ("Deep Learning", "Deep Learning", "Strengthen LayerNorm vs BatchNorm and gradient flow explanations.", "6.6/10 avg"),
            ("AI Agents", "AI Agents", "Practice ReAct planning loops, tool schemas, and memory guardrails.", "7.1/10 avg"),
            ("RAG", "RAG", "Drill hybrid retrieval, chunking trade-offs, and groundedness metrics.", "7.8/10 avg"),
        ]
        for dom_id, title, reason, stat in recs:
            st.markdown(
                f'<div class="glass-card" style="margin-bottom:.45rem;padding:1rem 1.15rem">'
                f'<div style="display:flex;justify-content:space-between;align-items:center">'
                f'<strong style="font-family:\'Space Grotesk\',sans-serif;color:#fff">{html.escape(title)}</strong>'
                f'<span class="pill" style="font-size:.7rem;padding:.18rem .55rem">{html.escape(stat)}</span>'
                f'</div>'
                f'<div class="muted" style="font-size:.84rem;margin-top:.28rem">{html.escape(reason)}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )
            if st.button(f"Practice {title} →", key=f"home_rec_{dom_id}", use_container_width=True, type="secondary"):
                st.session_state.selected_domain = dom_id
                go("Interview Setup")
                st.rerun()


# ---------------------------------------------------------------------------
# Page 3: Interview Setup (Section 4)
# ---------------------------------------------------------------------------
def page_setup(total_backend_q: int) -> None:
    st.markdown('<div class="eyebrow">CONFIGURE INTERVIEW ROOM</div>', unsafe_allow_html=True)
    st.title("Interview Setup")
    st.caption("Select your technical domain card, difficulty level, and question count to launch your AI session.")

    left, right = st.columns([1.45, 0.95], gap="large")
    with left:
        name_val = st.text_input(
            "Candidate name",
            value=st.session_state.student_name,
            placeholder="Enter your full name",
        )
        st.session_state.student_name = name_val

        st.markdown("#### Select Technical Domain")
        full_selected = st.session_state.selected_domain == "Full Track"
        if st.button(
            ("✓  " if full_selected else "") + f"Full Track — All 8 Domains ({total_backend_q} Core Prompts)",
            key="dom_full_track",
            use_container_width=True,
            type="primary" if full_selected else "secondary",
        ):
            st.session_state.selected_domain = "Full Track"
            st.rerun()

        st.write("")
        for row_start in range(0, len(DOMAINS), 4):
            row_items = DOMAINS[row_start:row_start + 4]
            cols = st.columns(4, gap="small")
            for col, dom in zip(cols, row_items):
                is_sel = st.session_state.selected_domain == dom["id"]
                cls = "domain-card selected" if is_sel else "domain-card"
                with col:
                    st.markdown(
                        f'<div class="{cls}">'
                        f'<div style="display:flex;justify-content:space-between;align-items:center">'
                        f'<span class="eyebrow" style="color:{dom["color"]};font-size:.66rem">{html.escape(dom["short"])}</span>'
                        f'<span style="color:#22d3ee;font-size:.82rem">{"●" if is_sel else "○"}</span>'
                        f'</div>'
                        f'<div style="font-family:\'Space Grotesk\',sans-serif;font-weight:700;font-size:.94rem;color:#fff;margin:.38rem 0 .25rem">{html.escape(dom["id"])}</div>'
                        f'<div class="muted" style="font-size:.76rem;line-height:1.35">{html.escape(dom["tagline"])}</div>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )
                    if st.button(
                        "Selected" if is_sel else "Select",
                        key=f"sel_dom_{dom['id']}",
                        use_container_width=True,
                        type="primary" if is_sel else "secondary",
                    ):
                        st.session_state.selected_domain = dom["id"]
                        st.rerun()

        st.write("")
        d_col, q_col = st.columns(2, gap="medium")
        with d_col:
            diff_opts = ["Beginner", "Intermediate", "Advanced"]
            diff_idx = diff_opts.index(st.session_state.difficulty) if st.session_state.difficulty in diff_opts else 1
            diff = st.radio("Difficulty level", diff_opts, index=diff_idx, horizontal=True)
            st.session_state.difficulty = diff

        with q_col:
            max_q = 8 if st.session_state.selected_domain == "Full Track" else 3
            default_q = min(max_q, max(1, int(st.session_state.question_count)))
            q_count = st.slider("Number of questions", min_value=1, max_value=max_q, value=default_q)
            st.session_state.question_count = q_count

    with right:
        display_name = name_val.strip() or "Awaiting Candidate"
        dom_label = st.session_state.selected_domain
        mode_tag = "Preview Mode" if "Preview" in st.session_state.backend_mode else "Ollama Llama 3"
        st.markdown(
            f'<div class="pass-3d">'
            f'<div style="display:flex;justify-content:space-between;align-items:center">'
            f'<span class="eyebrow">HOLOGRAPHIC INTERVIEW PASS</span>'
            f'<span class="live-badge" style="padding:.22rem .58rem;font-size:.66rem"><span class="pulse-dot"></span>READY</span>'
            f'</div>'
            f'<h3 style="margin:.75rem 0 .2rem">{html.escape(display_name)}</h3>'
            f'<div class="muted" style="font-size:.86rem">{html.escape(dom_label)}</div>'
            f'<div class="pass-grid">'
            f'<div class="pass-cell"><div class="eyebrow" style="font-size:.64rem">DIFFICULTY</div><div style="font-weight:700;font-size:1.05rem;margin-top:.15rem">{html.escape(st.session_state.difficulty)}</div></div>'
            f'<div class="pass-cell"><div class="eyebrow" style="font-size:.64rem">QUESTIONS</div><div style="font-weight:700;font-size:1.05rem;margin-top:.15rem">{st.session_state.question_count}</div></div>'
            f'<div class="pass-cell"><div class="eyebrow" style="font-size:.64rem">EST. TIME</div><div style="font-weight:700;font-size:1.05rem;margin-top:.15rem">~{st.session_state.question_count * 2}m</div></div>'
            f'<div class="pass-cell"><div class="eyebrow" style="font-size:.64rem">AI ENGINE</div><div style="font-weight:700;font-size:1.05rem;margin-top:.15rem;color:#22d3ee">{html.escape(mode_tag)}</div></div>'
            f'</div>'
            f'<div class="muted" style="font-size:.8rem">Core prompts come from <code>questions.py</code>; evaluations are powered by <code>MockInterviewAgent</code>.</div>'
            f'</div>',
            unsafe_allow_html=True,
        )
        st.write("")
        if st.button("Start Interview →", use_container_width=True, key="btn_start_interview"):
            if not name_val.strip():
                st.error("Please enter a candidate name before starting the interview.")
            else:
                start_new_session(
                    name_val,
                    st.session_state.selected_domain,
                    st.session_state.difficulty,
                    st.session_state.question_count,
                )
                st.rerun()


# ---------------------------------------------------------------------------
# Page 4: Mock Interview Room (Section 5)
# ---------------------------------------------------------------------------
def page_interview() -> None:
    st.markdown('<div class="eyebrow">LIVE AI INTERVIEW ROOM</div>', unsafe_allow_html=True)
    st.title("Mock Interview")

    if not st.session_state.interview_started or not st.session_state.agent:
        st.info("Configure your domain, difficulty, and candidate name to start an interview.")
        if st.button("Go to Interview Setup →", key="int_go_setup"):
            go("Interview Setup")
            st.rerun()
        return

    if st.session_state.interview_finished:
        st.success("Interview completed and saved!")
        c1, c2, _ = st.columns([1.2, 1.2, 2])
        if c1.button("View AI Evaluation", use_container_width=True):
            go("AI Evaluation")
            st.rerun()
        if c2.button("Open Interview Reports →", use_container_width=True):
            go("Interview Reports")
            st.rerun()
        return

    qs = st.session_state.session_questions
    total = len(qs)
    idx = st.session_state.question_index
    done = len(st.session_state.agent.history)

    if idx >= total:
        complete_and_save_report()
        st.rerun()
        return

    item = qs[idx]
    st.progress(done / total if total else 0)
    st.caption(f"Candidate: {st.session_state.student_name} · Question {idx + 1} of {total} · {done} evaluated")

    nodes = []
    for i in range(total):
        if i < done:
            nodes.append(f'<span class="step-node done">✓ Q{i + 1}</span>')
        elif i == idx:
            nodes.append(f'<span class="step-node active">● Q{i + 1}</span>')
        else:
            nodes.append(f'<span class="step-node">Q{i + 1}</span>')
    st.markdown(f'<div class="step-rail">{"".join(nodes)}</div>', unsafe_allow_html=True)

    av_col, stage_col = st.columns([0.85, 1.55], gap="large")
    with av_col:
        s_ms = int((st.session_state.session_started_ts or time.time()) * 1000)
        q_ms = int((st.session_state.question_started_ts or time.time()) * 1000)
        av_status = "Evaluated" if st.session_state.current_evaluated else "Listening"
        render_3d_interviewer_avatar(av_status, s_ms, q_ms)

    with stage_col:
        st.markdown(
            f'<div class="question-box">'
            f'<div style="display:flex;justify-content:space-between;align-items:center;gap:.5rem">'
            f'<span class="eyebrow">{html.escape(item["topic"])} · QUESTION {idx + 1}/{total}</span>'
            f'<span class="pill" style="font-size:.7rem;padding:.18rem .58rem">{html.escape(item.get("difficulty", st.session_state.difficulty))}</span>'
            f'</div>'
            f'<h3 style="margin:.55rem 0 0;font-size:1.34rem;line-height:1.38">{html.escape(item["question"])}</h3>'
            f'<div>'
            f'<span class="hint-chip">Define core concept</span>'
            f'<span class="hint-chip">Explain mechanism</span>'
            f'<span class="hint-chip">Give concrete example</span>'
            f'</div>'
            f'</div>',
            unsafe_allow_html=True,
        )

        with st.form(f"answer_form_{idx}"):
            answer = st.text_area(
                "Your answer",
                height=190,
                placeholder="Type your technical explanation here...",
                key=f"ans_box_{idx}",
            )
            submit = st.form_submit_button(
                "Submit Answer",
                use_container_width=True,
                disabled=st.session_state.current_evaluated,
            )

        if submit:
            if not answer.strip():
                st.warning("Please write an answer before submitting.")
            else:
                elapsed = int(time.time() - (st.session_state.question_started_ts or time.time()))
                use_preview = "Preview" in st.session_state.backend_mode
                with st.spinner("Llama 3 AI Coach is evaluating your technical answer..."):
                    if use_preview:
                        time.sleep(0.6)
                        raw_eval, score = preview_evaluate_locally(item["topic"], item["question"], answer.strip())
                        st.session_state.agent.total_score += score
                        st.session_state.agent.history.append({
                            "topic": item["topic"],
                            "question": item["question"],
                            "answer": answer.strip(),
                            "evaluation": raw_eval,
                            "score": score,
                        })
                    else:
                        raw_eval = st.session_state.agent.evaluate_answer(
                            item["topic"], item["question"], answer.strip()
                        )
                        score = int(st.session_state.agent.history[-1].get("score", 0))

                record = enrich_evaluation_record(
                    item["topic"], item["question"], answer.strip(), raw_eval, score, elapsed
                )
                st.session_state.eval_records.append(record)
                st.session_state.selected_eval_idx = len(st.session_state.eval_records) - 1
                st.session_state.current_evaluated = True
                st.rerun()

        if st.session_state.current_evaluated and st.session_state.eval_records:
            latest = st.session_state.eval_records[-1]
            st.success(f"Answer evaluated · Score: {latest['score']}/10")
            b1, b2 = st.columns(2, gap="small")
            is_last = idx + 1 >= total
            next_label = "Finish & Save Report →" if is_last else "Next Question →"
            if b1.button(next_label, use_container_width=True, key=f"next_q_{idx}"):
                st.session_state.question_index += 1
                st.session_state.current_evaluated = False
                st.session_state.question_started_ts = time.time()
                if is_last:
                    complete_and_save_report()
                    go("Interview Reports")
                st.rerun()
            if b2.button("Inspect AI Evaluation", use_container_width=True, type="secondary", key=f"go_eval_{idx}"):
                go("AI Evaluation")
                st.rerun()


# ---------------------------------------------------------------------------
# Page 5: AI Evaluation (Section 6)
# ---------------------------------------------------------------------------
def page_evaluation() -> None:
    st.markdown('<div class="eyebrow">STRUCTURED FEEDBACK BREAKDOWN</div>', unsafe_allow_html=True)
    st.title("AI Evaluation")

    records = st.session_state.eval_records
    if records:
        if len(records) > 1:
            options = [f"Q{i + 1} · {r['topic']} ({r['score']}/10)" for i, r in enumerate(records)]
            cur_idx = st.session_state.selected_eval_idx
            if cur_idx < 0 or cur_idx >= len(records):
                cur_idx = len(records) - 1
            chosen = st.selectbox("Select evaluated question", options, index=cur_idx)
            rec = records[options.index(chosen)]
        else:
            rec = records[0]
    else:
        st.info("Showing a sample evaluation preview. Submit an answer in Mock Interview to evaluate your own response.")
        rec = SAMPLE_EVALUATION_PREVIEW

    top_left, top_right = st.columns([0.82, 1.58], gap="large")
    with top_left:
        render_score_ring_html(rec["score"], 10.0, "OVERALL ANSWER SCORE")

    with top_right:
        bars_html = (
            '<div class="glass-card" style="padding:1.25rem">'
            '<div class="eyebrow" style="margin-bottom:.65rem">RUBRIC DIMENSIONS</div>'
            + render_3d_bar("Technical Accuracy", rec["accuracy"], "linear-gradient(90deg,#22d3ee,#3b82f6)")
            + render_3d_bar("Concept Clarity", rec["clarity"], "linear-gradient(90deg,#3b82f6,#8b5cf6)")
            + render_3d_bar("Communication Quality", rec["communication"], "linear-gradient(90deg,#34d399,#22d3ee)")
            + "</div>"
        )
        st.markdown(bars_html, unsafe_allow_html=True)

    st.write("")
    st.markdown(
        f'<div class="question-box">'
        f'<div class="eyebrow">{html.escape(rec["topic"])}</div>'
        f'<h3 style="margin:.35rem 0 0">{html.escape(rec["question"])}</h3>'
        f'</div>',
        unsafe_allow_html=True,
    )

    c1, c2 = st.columns(2, gap="medium")
    with c1:
        strength_items = "".join(f'<li style="margin-bottom:.35rem">{html.escape(s)}</li>' for s in rec["strengths"])
        st.markdown(
            f'<div class="glass-card">'
            f'<div class="eyebrow" style="color:#34d399">STRENGTHS</div>'
            f'<ul style="margin:.65rem 0 0;padding-left:1.15rem">{strength_items}</ul>'
            f'</div>',
            unsafe_allow_html=True,
        )
    with c2:
        imp_items = "".join(f'<li style="margin-bottom:.35rem">{html.escape(a)}</li>' for a in rec["improvements"])
        st.markdown(
            f'<div class="glass-card">'
            f'<div class="eyebrow" style="color:#fbbf24">AREAS FOR IMPROVEMENT</div>'
            f'<ul style="margin:.65rem 0 0;padding-left:1.15rem">{imp_items}</ul>'
            f'<div class="muted" style="margin-top:.75rem;font-size:.84rem"><strong>Coach Tip:</strong> {html.escape(rec["suggestion"])}</div>'
            f'</div>',
            unsafe_allow_html=True,
        )

    st.write("")
    st.markdown(
        f'<div class="glass-card">'
        f'<div class="eyebrow" style="color:#22d3ee">SUGGESTED IDEAL ANSWER</div>'
        f'<p style="margin:.6rem 0 0;line-height:1.65;color:#e2ebff">{html.escape(rec["ideal_answer"])}</p>'
        f'</div>',
        unsafe_allow_html=True,
    )

    with st.expander("Candidate answer & raw backend evaluation"):
        st.markdown("**Submitted Answer:**")
        st.write(rec["answer"])
        st.markdown("**Raw Evaluation Output:**")
        st.code(rec["raw"], language="text")


# ---------------------------------------------------------------------------
# Page 6: Performance Analytics (Section 7)
# ---------------------------------------------------------------------------
def page_analytics() -> None:
    st.markdown('<div class="eyebrow">DATA & SKILL TELEMETRY</div>', unsafe_allow_html=True)
    st.title("Performance Analytics")

    live_recs = st.session_state.eval_records
    using_live = len(live_recs) > 0
    if not using_live:
        st.info("Displaying sample analytics preview. Answer questions in Mock Interview to chart live session scores.")

    if using_live:
        topic_buckets: dict[str, list[int]] = {}
        for r in live_recs:
            topic_buckets.setdefault(r["topic"], []).append(r["score"])
        subject_rows = [
            {"topic": t, "score": round(sum(v) / len(v), 2), "questions": len(v)}
            for t, v in topic_buckets.items()
        ]
        trend_rows = [
            {"session": f"Q{i + 1}", "topic": r["topic"], "score": float(r["score"])}
            for i, r in enumerate(live_recs)
        ]
        overall_avg = sum(r["score"] for r in live_recs) / len(live_recs)
        history_rows = [
            {
                "Session": f"Q{i + 1}",
                "Topic": r["topic"],
                "Score": r["score"],
                "Accuracy": f"{r['accuracy']}%",
            }
            for i, r in enumerate(live_recs)
        ]
    else:
        subject_rows = SAMPLE_SUBJECT_SCORES
        trend_rows = SAMPLE_TREND_HISTORY
        overall_avg = sum(s["score"] for s in SAMPLE_SUBJECT_SCORES) / len(SAMPLE_SUBJECT_SCORES)
        history_rows = [
            {
                "Session": r["date"],
                "Topic": r["topic"],
                "Score": round(r["average_score"], 1),
                "Summary": r["summary"][:65] + "...",
            }
            for r in SAMPLE_REPORTS
        ]

    sorted_subs = sorted(subject_rows, key=lambda x: x["score"], reverse=True)
    strongest = sorted_subs[0]
    weakest = sorted_subs[-1]

    k1, k2, k3, k4 = st.columns(4, gap="medium")
    k1.metric("Overall Performance", f"{overall_avg:.2f}/10")
    k2.metric("Strongest Domain", strongest["topic"], f"{strongest['score']:.1f}/10")
    k3.metric("Focus Domain", weakest["topic"], f"{weakest['score']:.1f}/10")
    k4.metric("Topics Covered", len(subject_rows))

    st.write("")
    render_3d_analytics_charts(subject_rows, trend_rows)

    st.write("")
    c1, c2 = st.columns(2, gap="medium")
    with c1:
        st.markdown(
            f'<div class="glass-card">'
            f'<div class="eyebrow" style="color:#34d399">STRENGTH ANALYSIS</div>'
            f'<h3 style="margin:.45rem 0">{html.escape(strongest["topic"])} ({strongest["score"]:.1f}/10)</h3>'
            f'<div class="muted">Highest technical precision and clarity across your evaluated prompts.</div>'
            f'</div>',
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            f'<div class="glass-card">'
            f'<div class="eyebrow" style="color:#fbbf24">WEAKNESS &amp; FOCUS AREA</div>'
            f'<h3 style="margin:.45rem 0">{html.escape(weakest["topic"])} ({weakest["score"]:.1f}/10)</h3>'
            f'<div class="muted">Recommended next domain to reinforce foundational mechanisms and examples.</div>'
            f'</div>',
            unsafe_allow_html=True,
        )

    st.write("")
    st.markdown("### Interview History")
    df = pd.DataFrame(history_rows)
    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Score": st.column_config.ProgressColumn(
                "Score", min_value=0, max_value=10, format="%.1f/10"
            )
        },
    )

    st.write("")
    st.markdown("### Recommended Topics to Practice")
    rec_cols = st.columns(min(3, len(sorted_subs)), gap="medium")
    for col, sub in zip(rec_cols, list(reversed(sorted_subs))[:3]):
        dom_match = DOMAIN_BY_BACKEND.get(sub["topic"], DOMAINS[0])
        with col:
            st.markdown(
                f'<div class="glass-card" style="padding:1rem">'
                f'<div class="eyebrow">{html.escape(sub["topic"])}</div>'
                f'<div style="font-weight:700;font-size:1.05rem;margin:.25rem 0">{sub["score"]:.1f}/10 avg</div>'
                f'<div class="muted" style="font-size:.82rem">{html.escape(dom_match["tagline"])}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )
            if st.button(f"Practice {dom_match['short']} →", key=f"an_rec_{sub['topic']}", use_container_width=True, type="secondary"):
                st.session_state.selected_domain = dom_match["id"]
                go("Interview Setup")
                st.rerun()


# ---------------------------------------------------------------------------
# Page 7: Interview Reports (Section 8)
# ---------------------------------------------------------------------------
def page_reports() -> None:
    st.markdown('<div class="eyebrow">EXPORTABLE INTERVIEW SUMMARIES</div>', unsafe_allow_html=True)
    st.title("Interview Reports")
    st.caption("View detailed AI evaluations and download text reports generated by SmartHire.")

    all_reports = st.session_state.completed_reports + SAMPLE_REPORTS
    for rep in all_reports:
        _, color, _ = get_tier(rep["average_score"], 10.0)
        badge_txt = "SAMPLE PREVIEW" if rep.get("is_sample") else "SAVED SESSION"
        st.markdown(
            f'<div class="glass-card" style="margin-bottom:.6rem;padding:1.15rem 1.3rem">'
            f'<div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:.8rem">'
            f'<div>'
            f'<span class="eyebrow" style="font-size:.66rem">{badge_txt} · {html.escape(rep["date"])} · {html.escape(rep["difficulty"])}</span>'
            f'<h3 style="margin:.25rem 0 .2rem;font-size:1.15rem">{html.escape(rep["topic"])} — {html.escape(rep["candidate_name"])}</h3>'
            f'<div class="muted" style="font-size:.88rem">{html.escape(rep["summary"])}</div>'
            f'</div>'
            f'<div style="text-align:right">'
            f'<div style="font-family:\'Space Grotesk\',sans-serif;font-size:1.3rem;font-weight:700;color:{color}">{rep["total_score"]}/{rep["max_score"]}</div>'
            f'<div class="muted" style="font-size:.78rem">Avg {rep["average_score"]:.2f}/10</div>'
            f'</div>'
            f'</div>'
            f'</div>',
            unsafe_allow_html=True,
        )
        c1, c2, _ = st.columns([1.0, 1.1, 2.2], gap="small")
        if c1.button("View Report", key=f"view_{rep['id']}", use_container_width=True, type="secondary"):
            st.session_state.selected_report_id = (
                None if st.session_state.selected_report_id == rep["id"] else rep["id"]
            )
        c2.download_button(
            "⬇ Download Report",
            rep["report_text"].encode("utf-8"),
            file_name=rep["filename"],
            mime="text/plain",
            key=f"dl_{rep['id']}",
            use_container_width=True,
        )

        if st.session_state.selected_report_id == rep["id"]:
            with st.container(border=True):
                st.markdown(f"#### Report Viewer · {rep['filename']}")
                st.text_area(
                    "Formatted report",
                    rep["report_text"],
                    height=320,
                    key=f"txt_{rep['id']}",
                )
        st.write("")


# ---------------------------------------------------------------------------
# Page 8: Settings (Backend & Motion Preferences)
# ---------------------------------------------------------------------------
def page_settings(total_backend_q: int) -> None:
    st.markdown('<div class="eyebrow">PLATFORM CONFIGURATION</div>', unsafe_allow_html=True)
    st.title("Settings")
    st.caption("Switch between your live local Python/Llama 3 backend and offline preview mode.")

    with st.container(border=True):
        modes = [
            "Live Python Backend (Ollama Llama 3)",
            "Interactive Preview Mode (Offline Sample Evaluator)",
        ]
        cur_idx = 0 if st.session_state.backend_mode == modes[0] else 1
        chosen_mode = st.radio("Evaluation engine mode", modes, index=cur_idx)
        st.session_state.backend_mode = chosen_mode

        reduced = st.checkbox("Reduce 3D & hover motion", value=st.session_state.reduced_motion)
        st.session_state.reduced_motion = reduced

        st.divider()
        st.markdown("**Connected Python Backend Modules**")
        st.markdown(
            f"- `questions.py`: {total_backend_q} configured core prompts\n"
            "- `interview_agent.py`: `MockInterviewAgent` scoring & report generator\n"
            "- `llm_engine.py`: Ollama API (`http://localhost:11434/api/generate`, model `llama3`)\n"
            "- `report_generator.py`: Saves `.txt` transcripts into `reports/`"
        )

        st.write("")
        if st.button("Reset Active Interview Session", type="secondary"):
            clear_answer_widgets()
            for k in (
                "agent", "session_questions", "question_index", "current_evaluated",
                "eval_records", "interview_started", "interview_finished",
            ):
                st.session_state[k] = DEFAULTS[k]
            st.success("Active interview session cleared.")


# ---------------------------------------------------------------------------
# Application Entrypoint
# ---------------------------------------------------------------------------
def main() -> None:
    _, _, _, total_backend_q = get_backend_catalog()
    st.markdown(get_theme_css(st.session_state.reduced_motion), unsafe_allow_html=True)
    render_sidebar(total_backend_q)

    page = st.session_state.page
    if page == "Landing":
        page_landing(total_backend_q)
    elif page == "Home":
        page_home()
    elif page == "Interview Setup":
        page_setup(total_backend_q)
    elif page == "Mock Interview":
        page_interview()
    elif page == "AI Evaluation":
        page_evaluation()
    elif page == "Performance Analytics":
        page_analytics()
    elif page == "Interview Reports":
        page_reports()
    elif page == "Settings":
        page_settings(total_backend_q)
    else:
        page_landing(total_backend_q)

    st.markdown(
        '<div style="text-align:center;padding:2.2rem 0 .4rem;color:#64748b;font-size:.75rem;letter-spacing:.09em">'
        'SMARTHIRE · 3D AI-POWERED MOCK INTERVIEW PLATFORM · BUILT WITH PYTHON &amp; STREAMLIT'
        '</div>',
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
