from __future__ import annotations

import logging

from app.engine.confusables import check_confusables
from app.engine.dictionary import DictionaryProvider
from app.engine.grammar import check_grammar
from app.engine.homoglyphs import check_homoglyphs
from app.engine.models import Category, Correction
from app.engine.ranker import rank_corrections
from app.engine.repeats import check_repeated_words
from app.engine.spelling import _is_implausible, check_spelling
from app.engine.text import to_nfc, tokenize

_log = logging.getLogger(__name__)

# Product surface: зөв бичих only (no word-choice / official-style noise).
# Glued-word grammar hits are remapped to SPELLING below.
_KEEP = {Category.SPELLING, Category.REDUNDANCY}

# Above this size, prefetch + seal Hunspell so mid/long checks stay snappy.
_LONG_DOC_CHARS = 8_000


def _hunspell_warm_budget(char_count: int) -> float:
    """Spend less wall time warming mid-size docs; keep headroom for huge ones."""
    if char_count >= 80_000:
        return 2.0
    if char_count >= 30_000:
        return 1.2
    return 0.7


class LanguageEngine:
    def __init__(self, dictionary: DictionaryProvider | None = None) -> None:
        self.dictionary = dictionary or DictionaryProvider()

    def check(self, text: str, style: str = "government_official") -> list[Correction]:
        del style
        if not text.strip():
            return []
        _ = to_nfc(text)
        tokens = tokenize(text)
        long_doc = len(text) >= _LONG_DOC_CHARS
        if long_doc:
            self.dictionary.warm_document_lookups(
                (token.text for token in tokens),
                budget_seconds=_hunspell_warm_budget(len(text)),
                skip=_is_implausible,
            )
            self.dictionary.seal_lookups()
        raw: list[Correction] = []
        try:
            for checker in (
                lambda: check_repeated_words(tokens, text),
                lambda: check_homoglyphs(tokens, self.dictionary),
                lambda: check_confusables(tokens, self.dictionary),
                # Particle harmony + glued splits (байна үү→уу, ажиллажбайна→…).
                lambda: check_grammar(tokens, text, self.dictionary),
                lambda: check_spelling(tokens, self.dictionary),
            ):
                try:
                    raw.extend(checker())
                except Exception:
                    _log.exception("checker failed")
        finally:
            if long_doc:
                self.dictionary.unseal_lookups()
        # Prefer glued-split marks over a later unknown_word on the same span.
        spanned = {(item.start, item.end) for item in raw if item.rule_id != "unknown_word"}
        kept: list[Correction] = []
        _grammar_keep = (
            "glued_",
            "separate_",
            "question_particle_harmony",
            "ve_particle_harmony",
            "directive_harmony",
        )
        for item in raw:
            if item.category not in _KEEP and not (
                item.category == Category.GRAMMAR
                and item.rule_id
                and item.rule_id.startswith(_grammar_keep)
            ):
                continue
            if item.rule_id == "unknown_word" and (item.start, item.end) in spanned:
                continue
            # Present every mark as spelling in the editor.
            if item.category != Category.SPELLING:
                item = item.model_copy(update={"category": Category.SPELLING})
            kept.append(item)
        return rank_corrections(kept)
