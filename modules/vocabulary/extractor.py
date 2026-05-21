"""Extract unknown words from article text."""
from __future__ import annotations

import logging
import re
from collections import Counter

from core.database import get_db, WordRepository
from modules.vocabulary.manager import VocabularyManager

logger = logging.getLogger(__name__)


class VocabularyExtractor:
    """Extract and rank vocabulary from text, filtering out known/common words."""

    # Common words to skip (top 2000 most frequent English words - partial list)
    # Full implementation would use a proper frequency list
    STOP_WORDS = {
        "the", "be", "to", "of", "and", "a", "in", "that", "have", "i", "it",
        "for", "not", "on", "with", "he", "as", "you", "do", "at", "this",
        "but", "his", "by", "from", "they", "we", "say", "her", "she", "or",
        "an", "will", "my", "one", "all", "would", "there", "their", "what",
        "so", "up", "out", "if", "about", "who", "get", "which", "go", "me",
        "when", "make", "can", "like", "time", "no", "just", "him", "know",
        "take", "people", "into", "year", "your", "good", "some", "could",
        "them", "see", "other", "than", "then", "now", "look", "only", "come",
        "its", "over", "think", "also", "back", "after", "use", "two", "how",
        "our", "work", "first", "well", "way", "even", "new", "want", "because",
        "any", "these", "give", "day", "most", "us", "is", "are", "was", "were",
        "been", "has", "had", "did", "does", "each", "every", "many", "more",
        "much", "very", "should", "would", "may", "might", "must", "shall",
        "being", "doing", "having", "the", "a", "an", "this", "that", "these",
    }

    # NLTK stopwords as backup
    try:
        from nltk.corpus import stopwords
        NLTK_STOP = set(stopwords.words("english"))
    except (ImportError, LookupError):
        NLTK_STOP = set()

    ALL_STOP = STOP_WORDS | NLTK_STOP

    def __init__(self, db=None) -> None:
        self.db = db or get_db()
        self.word_repo = WordRepository(self.db)
        self.vocab_manager = VocabularyManager(self.db)

    def extract_from_article(
        self,
        text: str,
        article_id: int,
        max_words: int = 20,
    ) -> list[dict]:
        """
        Extract significant vocabulary from article text.

        Returns list of {word, count, is_awl, is_known, sentence} sorted by
        significance (AWL words first, then by frequency).
        """
        tokens = self._tokenize(text)
        word_counts = Counter(tokens)

        # Filter: skip stopwords, short words, numbers
        candidates = {
            w: c for w, c in word_counts.items()
            if w not in self.ALL_STOP
            and len(w) >= 4
            and not w.isdigit()
            and c >= 1
        }

        # Categorize each word
        results = []
        for word, count in candidates.items():
            lemma = word  # basic; could add lemmatization
            existing = self.word_repo.get_by_lemma(lemma)
            is_awl = existing is not None and existing.awl_sublist > 0
            is_known = existing is not None and self.vocab_manager.get_user_vocab(existing.id) is not None

            sentence = self._find_sentence(text, word)

            results.append({
                "word": lemma,
                "count": count,
                "is_awl": is_awl,
                "is_known": is_known,
                "sentence": sentence,
            })

        # Sort: AWL words first, then by frequency
        results.sort(key=lambda x: (not x["is_awl"], -x["count"]))
        return results[:max_words]

    def _tokenize(self, text: str) -> list[str]:
        """Tokenize into lowercase word tokens."""
        return re.findall(r"[a-zA-Z]{2,}", text.lower())

    def _find_sentence(self, text: str, word: str) -> str:
        """Find a sentence containing the given word."""
        sentences = re.split(r"(?<=[.!?])\s+", text)
        for s in sentences:
            if re.search(rf"\b{re.escape(word)}\b", s, re.IGNORECASE):
                return s.strip()[:200]  # Trim very long sentences
        return ""
