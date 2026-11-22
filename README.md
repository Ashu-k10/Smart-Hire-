# SmartHire Streamlit UI

Copy `app.py` and `requirements.txt` into the same folder as your existing:
- `questions.py`
- `interview_agent.py`
- `report_generator.py`
- `llm_engine.py`

Install and run:

```bash
pip install -r requirements.txt
ollama pull llama3
ollama serve
```

In another terminal:

```bash
streamlit run app.py
```

Open http://localhost:8501.

Includes Home Dashboard, Interview Setup, Interview, AI Evaluation,
Performance Dashboard, and Report screens. The UI includes glassmorphism
panels, hover lift effects, gradient accents, progress tracking, charts,
and report download.
