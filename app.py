"""Simple educational multi-agent system using LangChain.

Pipeline:
User Question -> Research Agent -> Writer Agent -> Editor Agent -> Coordinator Output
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


def parse_editor_output(editor_text: str) -> tuple[str, str]:
    """Extract feedback and revised answer from the editor output.

    Expected format:
    FEEDBACK: ...
    REVISED_ANSWER: ...
    """
    feedback_label = "FEEDBACK:"
    revised_label = "REVISED_ANSWER:"

    if feedback_label in editor_text and revised_label in editor_text:
        feedback_start = editor_text.find(feedback_label) + len(feedback_label)
        revised_start = editor_text.find(revised_label)
        feedback = editor_text[feedback_start:revised_start].strip()
        revised = editor_text[revised_start + len(revised_label) :].strip()
        return feedback, revised

    # Fallback keeps the demo resilient if formatting is imperfect.
    return "No separate feedback provided.", editor_text.strip()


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
            "You are an editor. Improve clarity, organization, and readability. "
            "Return exactly in this format:\n"
            "FEEDBACK: <brief feedback>\n"
            "REVISED_ANSWER: <improved final explanation>"
        ),
        logger=logger,
    )

    # Allow overriding the demo question via environment variable.
    user_question = os.getenv(
        "USER_QUESTION", "Explain what a multi-agent system is."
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
    logger.info("Step 2: Running Writer Agent")
    draft_explanation = writer_agent.run(writer_input)

    # Step 3: Editor Agent reviews and improves the draft.
    editor_input = (
        f"User question:\n{user_question}\n\n"
        f"Draft explanation:\n{draft_explanation.content}"
    )
    logger.info("Step 3: Running Editor Agent")
    editor_output = editor_agent.run(editor_input)

    editor_feedback, final_answer = parse_editor_output(editor_output.content)
    logger.info("Parsed editor feedback and revised answer.")
    logger.info("Final answer:\n%s", final_answer)

    # Step 4: Coordinator returns final output to the user.
    print_section("USER QUESTION", user_question)
    print_section("RESEARCH NOTES (from Research Agent)", research_notes.content)
    print_section("DRAFT EXPLANATION (from Writer Agent)", draft_explanation.content)
    print_section("EDITOR FEEDBACK (from Editor Agent)", editor_feedback)
    print_section("FINAL ANSWER (from Coordinator)", final_answer)
    print_section("LOG FILE", str(log_file.resolve()))
    logger.info("Run complete. Log file: %s", log_file.resolve())


if __name__ == "__main__":
    main()
