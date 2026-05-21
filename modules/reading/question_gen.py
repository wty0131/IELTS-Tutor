"""IELTS Reading question generator — 3 question types at band 6.5+."""
from __future__ import annotations

import json
import logging
import random
import re
from typing import Any

logger = logging.getLogger(__name__)


class QuestionGenerator:
    """
    Generate IELTS-style reading comprehension questions.

    Each passage generates exactly 3 question types (IELTS standard):
    1. True / False / Not Given (3 questions)
    2. Multiple Choice (3 questions, A-D)
    3. Sentence Completion (3 questions, words from passage)
    """

    def __init__(self, ai_client=None) -> None:
        self._ai = ai_client

    def generate(
        self,
        article_text: str,
        article_title: str = "",
    ) -> dict[str, list[dict[str, Any]]]:
        """
        Generate full question set for a passage.

        Returns: {"tfng": [...], "multiple_choice": [...], "sentence_completion": [...]}
        """
        if self._ai and hasattr(self._ai, 'is_available') and self._ai.is_available:
            return self._generate_with_ai(article_text, article_title)
        return self._generate_local(article_text)

    # ---- AI Generation ----

    def _generate_with_ai(self, text: str, title: str) -> dict[str, list[dict]]:
        from ai.prompts import READING_QUESTION_SYSTEM
        from ai.self_review import review_content

        prompt = f"""Generate IELTS Academic Reading questions for this passage at band 6.5-7.5 difficulty.

Title: {title}

Passage:
---
{text[:4000]}
---

Generate EXACTLY:
- 3 True/False/Not Given questions (subtle distinctions, not obvious)
- 3 Multiple Choice questions (4 options each, close distractors)
- 3 Sentence Completion questions (fill blank with word(s) from passage)

Return valid JSON:
{{"tfng": [{{"question": "...", "answer": "TRUE|FALSE|NOT_GIVEN", "paragraph": N, "explanation": "..."}}],
 "multiple_choice": [{{"question": "...", "options": ["A. ...", "B. ...", "C. ...", "D. ..."], "answer": "A", "paragraph": N, "explanation": "..."}}],
 "sentence_completion": [{{"question": "...", "answer": "...", "paragraph": N}}]}}"""

        try:
            raw = self._ai.send(prompt, system=READING_QUESTION_SYSTEM)
            reviewed = review_content(self._ai, raw, "question_gen")
            return self._parse_ai_response(reviewed)
        except Exception as e:
            logger.warning("AI question gen failed: %s", e)
            return self._generate_local(text)

    def _parse_ai_response(self, response: str) -> dict[str, list[dict]]:
        try:
            m = re.search(r"\{[\s\S]*\}", response)
            if m:
                data = json.loads(m.group())
                return {
                    "tfng": data.get("tfng", []),
                    "multiple_choice": data.get("multiple_choice", []),
                    "sentence_completion": data.get("sentence_completion", []),
                }
        except (json.JSONDecodeError, AttributeError):
            pass
        return {"tfng": [], "multiple_choice": [], "sentence_completion": []}

    # ---- Local Generation (no AI needed) ----

    def _generate_local(self, text: str) -> dict[str, list[dict]]:
        paragraphs = self._split_paragraphs(text)
        if len(paragraphs) < 3:
            # Split long text into pseudo-paragraphs
            sents = re.split(r"(?<=[.!?])\s+", text)
            chunk_size = max(1, len(sents) // 4)
            paragraphs = [
                " ".join(sents[i:i+chunk_size])
                for i in range(0, len(sents), chunk_size)
            ]

        return {
            "tfng": self._gen_tfng(paragraphs),
            "multiple_choice": self._gen_mc(paragraphs),
            "sentence_completion": self._gen_completion(paragraphs),
        }

    def _split_paragraphs(self, text: str) -> list[str]:
        paras = [p.strip() for p in text.split("\n\n") if len(p.split()) >= 15]
        if not paras:
            paras = [text]
        return paras

    def _gen_tfng(self, paragraphs: list[str]) -> list[dict]:
        """Generate True/False/Not Given questions from passage facts."""
        questions = []
        used_sentences = set()

        for pi, para in enumerate(paragraphs[:4]):
            sentences = [
                s.strip() for s in re.split(r"[.!?]+", para)
                if len(s.split()) >= 8 and s.strip() not in used_sentences
            ]
            if len(sentences) < 2:
                continue

            # TRUE: exact statement from passage
            true_sent = sentences[0]
            used_sentences.add(true_sent)
            questions.append({
                "type": "true_false_ng",
                "question": true_sent + ".",
                "answer": "TRUE",
                "paragraph": pi + 1,
                "explanation": "This is directly stated in paragraph " + str(pi + 1) + ".",
            })

            # FALSE: contradict a passage fact
            false_sent = sentences[1]
            used_sentences.add(false_sent)
            # Modify to create contradiction
            false_modified = self._contradict(false_sent)
            questions.append({
                "type": "true_false_ng",
                "question": false_modified + ".",
                "answer": "FALSE",
                "paragraph": pi + 1,
                "explanation": "The passage states the opposite: '" + false_sent[:80] + "...'",
            })

            # NOT GIVEN: plausible but not in passage
            ng_statement = self._make_not_given(false_sent)
            questions.append({
                "type": "true_false_ng",
                "question": ng_statement + ".",
                "answer": "NOT GIVEN",
                "paragraph": pi + 1,
                "explanation": "This information is not found anywhere in the passage.",
            })

            if len(questions) >= 9:
                break

        return questions[:3]

    def _gen_mc(self, paragraphs: list[str]) -> list[dict]:
        """Generate multiple choice questions with close distractors."""
        questions = []
        for pi, para in enumerate(paragraphs[:3]):
            sentences = [
                s.strip() for s in re.split(r"[.!?]+", para)
                if len(s.split()) >= 10
            ]
            if len(sentences) < 1:
                continue

            # Take a sentence that expresses a cause, opinion, or finding
            target = sentences[0]
            words = target.split()

            # Create question asking about the main point
            question_text = f"According to paragraph {pi+1}, what does the passage say about {' '.join(words[:6])}...?"

            correct_answer = " ".join(words[6:12]) if len(words) > 12 else " ".join(words[6:])
            correct = f"A. {correct_answer}"

            # Generate distractors by modifying key words
            distractors = self._make_distractors(correct_answer, words, pi)

            options = [correct] + [f"{chr(66+i)}. {d}" for i, d in enumerate(distractors[:3])]
            random.shuffle(options)
            answer_letter = next(opt[0] for opt in options if opt.startswith("A."))

            questions.append({
                "type": "multiple_choice",
                "question": question_text,
                "options": options,
                "answer": answer_letter,
                "paragraph": pi + 1,
                "explanation": f"Paragraph {pi+1} states: '{target[:100]}'",
            })

            if len(questions) >= 3:
                break

        return questions[:3]

    def _gen_completion(self, paragraphs: list[str]) -> list[dict]:
        """Generate sentence completion with words from passage."""
        questions = []
        for pi, para in enumerate(paragraphs[:3]):
            sentences = [
                s.strip() for s in re.split(r"[.!?]+", para)
                if 10 <= len(s.split()) <= 30
            ]
            for sent in sentences[:1]:
                words = sent.split()
                # Remove a key noun or noun phrase (2-3 words) for the blank
                mid = len(words) // 2
                blank_len = min(3, max(1, len(words) // 5))
                blank_start = mid
                blank_words = words[blank_start:blank_start + blank_len]
                answer = " ".join(blank_words)

                before = " ".join(words[:blank_start])
                after = " ".join(words[blank_start + blank_len:])
                question_text = before + " __________ " + after

                questions.append({
                    "type": "sentence_completion",
                    "question": question_text,
                    "answer": answer,
                    "paragraph": pi + 1,
                })

            if len(questions) >= 3:
                break

        return questions[:3]

    # ---- Helpers ----

    def _contradict(self, sentence: str) -> str:
        """Create a contradiction of a statement."""
        s = sentence
        # Negate verbs
        for pat, repl in [
            (r"\bis\b", "is not"),
            (r"\bare\b", "are not"),
            (r"\bwas\b", "was not"),
            (r"\bwere\b", "were not"),
            (r"\bhas\b", "has not"),
            (r"\bhave\b", "have not"),
            (r"\bwill\b", "will not"),
            (r"\bcan\b", "cannot"),
            (r"\bincreased\b", "decreased"),
            (r"\brisen\b", "fallen"),
            (r"\bmore\b", "less"),
            (r"\bmost\b", "few"),
            (r"\balways\b", "never"),
        ]:
            if re.search(pat, s):
                s = re.sub(pat, repl, s, count=1)
                return s
        # Fallback: add "not"
        return s.replace(" the ", " not the ", 1)

    def _make_not_given(self, sentence: str) -> str:
        """Create a plausible but unsupported statement."""
        # Add speculative elements not in original
        addons = [
            " significantly more than expected",
            " primarily due to government intervention",
            " across all demographic groups",
            " in comparison with previous decades",
            " despite opposition from experts",
        ]
        s = sentence.rstrip(".")
        return s + random.choice(addons)

    def _make_distractors(self, correct: str, words: list[str], para_idx: int) -> list[str]:
        """Generate plausible wrong answers."""
        distractors = []
        nouns = [w for w in words if len(w) > 4 and w[0].isupper()]
        if nouns:
            d1 = correct.replace(nouns[0], random.choice(nouns) if len(nouns) > 1 else nouns[0][::-1])
            distractors.append(d1)
        # Word-order distortion
        if len(words) > 8:
            mid = len(words) // 2
            shuffled = words[mid:] + words[:mid]
            distractors.append(" ".join(shuffled[:6]))
        # Opposite meaning
        opposites = {"increase": "decrease", "rise": "fall", "more": "less", "higher": "lower",
                      "positive": "negative", "support": "oppose", "benefit": "harm"}
        for w, opp in opposites.items():
            if w in correct.lower():
                distractors.append(correct.lower().replace(w, opp).title())
                break
        # Generic wrong answer
        distractors.append("There is insufficient information to determine this")
        return distractors[:3]

    # ---- Answer checking ----

    def check_answer(self, question: dict, user_answer: str) -> tuple[bool, str]:
        """Check user answer against correct answer."""
        correct = question.get("answer", "").strip()
        user = user_answer.strip()

        qtype = question.get("type", "")
        if qtype in ("true_false_ng",):
            correct_norm = correct.upper()
            user_norm = user.upper()[:2]  # "TR" → TRUE, "FA" → FALSE, "NO" → NOT GIVEN
            if user_norm in ("TR", "T"):
                user_norm = "TRUE"
            elif user_norm in ("FA", "F"):
                user_norm = "FALSE"
            elif user_norm in ("NO", "NG", "N"):
                user_norm = "NOT GIVEN"
            is_correct = user_norm == correct_norm
        elif qtype == "multiple_choice":
            is_correct = user.upper().startswith(correct.upper()[0])
        else:
            is_correct = user.lower().strip() == correct.lower().strip()

        return is_correct, question.get("explanation", "")

    def get_question_count(self) -> int:
        return 9  # 3 × 3 types
