"""Simple educational multi-agent system using LangChain.

Pipeline:
User Question -> Research Agent -> Writer Draft -> Editor Feedback -> Writer Revision -> Coordinator Output
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_openai import ChatOpenAI


@dataclass
class AgentResult:
    """Container for a single agent's text output."""

    content: str


class SimpleAgent:
    """A tiny wrapper around one LLM + one system prompt."""

    def __init__(
        self,
        name: str,
        llm: ChatOpenAI,
        system_prompt: str,
        logger: logging.Logger,
    ) -> None:
        self.name = name
        self.llm = llm
        self.system_prompt = system_prompt
        self.logger = logger

    def run(self, user_input: str) -> AgentResult:
        """Run the agent with its role prompt and a single input string."""
        self.logger.info("[%s] SYSTEM PROMPT:\n%s", self.name, self.system_prompt)
        self.logger.info("[%s] INPUT:\n%s", self.name, user_input)

        response = self.llm.invoke(
            [
                SystemMessage(content=self.system_prompt),
                HumanMessage(content=user_input),
            ]
        )
        output = response.content.strip()
        self.logger.info("[%s] OUTPUT:\n%s", self.name, output)
        return AgentResult(content=output)


def print_section(title: str, content: str) -> None:
    """Print a clearly separated section for terminal readability."""
    print(f"\n{'=' * 60}")
    print(title)
    print(f"{'=' * 60}")
    print(content)


def setup_logging() -> tuple[logging.Logger, Path]:
    """Create console + file logging so every interaction can be inspected later."""
    logs_dir = Path("logs")
    logs_dir.mkdir(exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = logs_dir / f"run_{timestamp}.log"

    logger = logging.getLogger("multi_agent_demo")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()
    logger.propagate = False

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(message)s", datefmt="%Y-%m-%d %H:%M:%S"
    )

    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    return logger, log_file


def log_handoff(
    logger: logging.Logger, from_agent: str, to_agent: str, message: str
) -> None:
    """Log the exact message being passed from one agent to the next."""
    logger.info("HANDOFF: %s -> %s", from_agent, to_agent)
    logger.info("HANDOFF MESSAGE:\n%s", message)


def write_visual_trace(
    log_file: Path,
    user_question: str,
    research_notes: str,
    handoff_research_to_writer: str,
    draft_explanation: str,
    handoff_writer_to_editor: str,
    editor_feedback: str,
    handoff_editor_to_writer: str,
    revised_explanation: str,
    handoff_writer_to_coordinator: str,
    final_answer: str,
) -> Path:
    """Write a human-friendly, visual trace of the run in Markdown format."""
    trace_file = log_file.with_name(f"{log_file.stem}_trace.md")
    trace_content = f"""# Multi-Agent Run Trace

## Flow

```text
[User Question]
      |
      v
[Research Agent]
      |
      v
[Writer Agent]
      |
      v
[Editor Agent]
      |
      v
[Writer Agent (Revision)]
      |
      v
[Coordinator Final Answer]
```

## 1) USER QUESTION

```text
{user_question}
```

## 2) RESEARCH NOTES (Research Agent)

```text
{research_notes}
```

## 3) HANDOFF: Research Agent -> Writer Agent

```text
{handoff_research_to_writer}
```

## 4) DRAFT EXPLANATION (Writer Agent)

```text
{draft_explanation}
```

## 5) HANDOFF: Writer Agent -> Editor Agent

```text
{handoff_writer_to_editor}
```

## 6) EDITOR FEEDBACK (Editor Agent)

```text
{editor_feedback}
```

## 7) HANDOFF: Editor Agent -> Writer Agent

```text
{handoff_editor_to_writer}
```

## 8) REVISED EXPLANATION (Writer Agent)

```text
{revised_explanation}
```

## 9) HANDOFF: Writer Agent -> Coordinator

```text
{handoff_writer_to_coordinator}
```

## 10) FINAL ANSWER (Coordinator)

```text
{final_answer}
```
"""
    trace_file.write_text(trace_content, encoding="utf-8")
    return trace_file


def main() -> None:
    """Coordinator workflow: call specialized agents in sequence."""
    load_dotenv()
    logger, log_file = setup_logging()
    logger.info("Coordinator started.")

    if not os.getenv("OPENAI_API_KEY"):
        logger.error("Missing OPENAI_API_KEY environment variable.")
        raise RuntimeError(
            "Missing OPENAI_API_KEY. Add it to your environment or a .env file."
        )

    # Same LLM for all agents. Roles are separated by system prompts.
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
    logger.info("Initialized shared LLM model: gpt-4o-mini")

    research_agent = SimpleAgent(
        name="Research Agent",
        llm=llm,
        system_prompt=(
            "You are a research assistant. "
            "Produce concise bullet point notes explaining the user's question. "
            "Keep it short and factual."
        ),
        logger=logger,
    )

    writer_agent = SimpleAgent(
        name="Writer Agent",
        llm=llm,
        system_prompt=(
            "You are a writer. Turn research notes into a clear and readable "
            "short explanation for beginners."
        ),
        logger=logger,
    )

    editor_agent = SimpleAgent(
        name="Editor Agent",
        llm=llm,
        system_prompt=(
            "You are an editor. Review the draft and give concise, actionable feedback. "
            "Do not rewrite the full answer. Return feedback only."
        ),
        logger=logger,
    )

    # Prompt for a question at runtime. If left blank, use env/default fallback.
    default_question = os.getenv(
        "USER_QUESTION", "Explain what a multi-agent system is."
    )
    user_question = (
        input(
            f"Enter your question (press Enter for default: {default_question}): "
        ).strip()
        or default_question
    )
    logger.info("User question: %s", user_question)

    # Step 1: Research Agent gathers key ideas.
    logger.info("Step 1: Running Research Agent")
    research_notes = research_agent.run(user_question)

    # Step 2: Writer Agent creates a draft from notes.
    writer_input = (
        f"User question:\n{user_question}\n\n"
        f"Research notes:\n{research_notes.content}"
    )
    log_handoff(logger, "Research Agent", "Writer Agent", writer_input)
    logger.info("Step 2: Running Writer Agent")
    draft_explanation = writer_agent.run(writer_input)

    # Step 3: Editor Agent reviews the draft and gives feedback.
    editor_input = (
        f"User question:\n{user_question}\n\n"
        f"Draft explanation:\n{draft_explanation.content}"
    )
    log_handoff(logger, "Writer Agent", "Editor Agent", editor_input)
    logger.info("Step 3: Running Editor Agent")
    editor_output = editor_agent.run(editor_input)
    editor_feedback = editor_output.content

    # Step 4: Writer Agent revises the draft using editor feedback.
    writer_revision_input = (
        f"User question:\n{user_question}\n\n"
        f"Original draft:\n{draft_explanation.content}\n\n"
        f"Editor feedback:\n{editor_feedback}\n\n"
        "Please revise the draft based on the feedback and return only the improved explanation."
    )
    log_handoff(logger, "Editor Agent", "Writer Agent", writer_revision_input)
    logger.info("Step 4: Running Writer Agent (revision pass)")
    revised_explanation = writer_agent.run(writer_revision_input)

    final_answer = revised_explanation.content
    coordinator_input = (
        f"Editor feedback:\n{editor_feedback}\n\n"
        f"Revised writer explanation:\n{final_answer}"
    )
    log_handoff(logger, "Writer Agent", "Coordinator", coordinator_input)
    logger.info("Applied editor feedback through writer revision pass.")
    logger.info("Final answer:\n%s", final_answer)
    trace_file = write_visual_trace(
        log_file=log_file,
        user_question=user_question,
        research_notes=research_notes.content,
        handoff_research_to_writer=writer_input,
        draft_explanation=draft_explanation.content,
        handoff_writer_to_editor=editor_input,
        editor_feedback=editor_feedback,
        handoff_editor_to_writer=writer_revision_input,
        revised_explanation=revised_explanation.content,
        handoff_writer_to_coordinator=coordinator_input,
        final_answer=final_answer,
    )
    logger.info("Wrote visual trace file: %s", trace_file.resolve())

    # Step 5: Coordinator returns final output to the user.
    print_section("USER QUESTION", user_question)
    print_section("RESEARCH NOTES (from Research Agent)", research_notes.content)
    print_section("DRAFT EXPLANATION (from Writer Agent)", draft_explanation.content)
    print_section("EDITOR FEEDBACK (from Editor Agent)", editor_feedback)
    print_section("REVISED EXPLANATION (from Writer Agent)", revised_explanation.content)
    print_section("FINAL ANSWER (from Coordinator)", final_answer)
    print_section("LOG FILE", str(log_file.resolve()))
    print_section("TRACE FILE (visual)", str(trace_file.resolve()))
    logger.info("Run complete. Log file: %s", log_file.resolve())


if __name__ == "__main__":
    main()
