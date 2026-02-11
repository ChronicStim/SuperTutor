from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable

from pypdf import PdfReader


@dataclass
class GeneratedQuestion:
    topic: str
    prompt: str
    answer: str


class LLMService:
    """Deterministic local placeholder for future LLM provider integration."""

    @staticmethod
    def generate_syllabus(subject: str) -> list[str]:
        base_topics = [
            "Core concepts and definitions",
            "Foundational problem-solving",
            "Intermediate applications",
            "Advanced scenarios",
            "Common mistakes and debugging",
            "Practice and exam strategy",
        ]
        return [f"{subject}: {topic}" for topic in base_topics]

    @staticmethod
    def generate_questions(subject: str, topics: Iterable[str], minimum: int = 10) -> list[GeneratedQuestion]:
        topic_list = list(topics)
        if not topic_list:
            topic_list = [f"{subject}: General Review"]

        questions: list[GeneratedQuestion] = []
        idx = 1
        while len(questions) < minimum:
            for topic in topic_list:
                prompt = f"Q{idx}. Explain or solve a representative problem for: {topic}."
                answer = (
                    f"A{idx}. A strong answer should define the key concept in '{topic}', "
                    "show the solving steps, and justify the final result."
                )
                questions.append(GeneratedQuestion(topic=topic, prompt=prompt, answer=answer))
                idx += 1
                if len(questions) >= minimum:
                    break
        return questions

    @staticmethod
    def generate_hint(question: str, correct_answer: str, submitted_answer: str, hint_count: int) -> str:
        return (
            f"Hint {hint_count}: Re-read the question and compare your approach to the expected structure. "
            "Focus on identifying the key concept first, then show each step clearly without skipping reasoning."
        )


class PDFQuestionExtractor:
    @staticmethod
    def extract_questions(file_path: str, topic_fallback: str) -> list[GeneratedQuestion]:
        reader = PdfReader(file_path)
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
        chunks = [chunk.strip() for chunk in re.split(r"\n\s*\n", text) if chunk.strip()]
        if not chunks:
            return []

        generated: list[GeneratedQuestion] = []
        for idx, chunk in enumerate(chunks, start=1):
            generated.append(
                GeneratedQuestion(
                    topic=topic_fallback,
                    prompt=f"PDF Q{idx}: {chunk[:500]}",
                    answer="Model-derived answer pending external LLM integration.",
                )
            )
        return generated
