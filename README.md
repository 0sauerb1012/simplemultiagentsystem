# What is a Multi-Agent System? (LangChain Demo)

This is a minimal educational Python project for a blog post titled **"What is a Multi-Agent System?"**.

It demonstrates how multiple specialized AI agents can collaborate on one task using a simple sequential pipeline.

## 1. What this project demonstrates

- Role specialization: each agent has one clear responsibility.
- Sequential collaboration: one agent's output becomes the next agent's input.
- A simple coordinator pattern: regular Python code orchestrates the workflow.
- Interaction logging: every agent prompt/input/output is saved to a run log file.

## 2. What a multi-agent system is

A multi-agent system is a setup where multiple agents (software entities with specific roles) work together to solve a problem.

In this demo, each agent does one small part of the work:
- Research Agent gathers key ideas.
- Writer Agent turns ideas into a readable draft.
- Editor Agent improves clarity and structure.
- Coordinator controls the sequence and returns the final answer.

## 3. Agent roles in this project

- **Coordinator (Python code in `app.py`)**
  - Receives the user question
  - Calls agents in order
  - Prints all intermediate and final outputs

- **Research Agent**
  - System prompt: "You are a research assistant..."
  - Output: concise bullet notes

- **Writer Agent**
  - System prompt: "You are a writer..."
  - Output: short explanation based on research notes

- **Editor Agent**
  - System prompt: "You are an editor..."
  - Output: feedback + revised final explanation

## 4. Architecture diagram

```text
User Question
    |
    v
Research Agent (bullet notes)
    |
    v
Writer Agent (draft explanation)
    |
    v
Editor Agent (feedback + revised answer)
    |
    v
Coordinator (prints final output)
```

## 5. Installation instructions

1. Create and activate a virtual environment:

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Set your API key:

```bash
cp .env.example .env
```

Then edit `.env` and add your real key:

```env
OPENAI_API_KEY=your_real_api_key_here
USER_QUESTION=Explain what a multi-agent system is.
```

`USER_QUESTION` is optional. If omitted, the app uses:
`Explain what a multi-agent system is.`

## 6. How to run the program

```bash
python app.py
```

## 7. Example output

```text
============================================================
USER QUESTION
============================================================
Explain what a multi-agent system is.

============================================================
RESEARCH NOTES (from Research Agent)
============================================================
- A multi-agent system uses multiple specialized agents.
- Each agent handles one role or subtask.
- Agents share outputs to complete a larger task.

============================================================
DRAFT EXPLANATION (from Writer Agent)
============================================================
A multi-agent system is a way of solving problems by splitting work across specialized AI agents...

============================================================
EDITOR FEEDBACK (from Editor Agent)
============================================================
The explanation is clear, but adding a concrete workflow example improves understanding.

============================================================
FINAL ANSWER (from Coordinator)
============================================================
A multi-agent system is a collaboration model where several AI agents with different roles work together on one problem...

============================================================
LOG FILE
============================================================
/path/to/project/logs/run_20260307_143800.log
```

## Notes

- This is intentionally simple for teaching purposes.
- It does **not** use memory, tools, web search, vector databases, RAG, or LangGraph.
- Logs are written to `logs/run_YYYYMMDD_HHMMSS.log` so you can inspect the full interaction history.
