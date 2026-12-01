from __future__ import annotations

from app.engine.dictionary import DictionaryProvider

FRONT = frozenset("эөүеи")
BACK = frozenset("аоуяёюы")

# School orthography: suffix vowels follow the last stem vowel (эв нэгдэл).
_ABLATIVE = {
    "а": "аас",
    "я": "аас",
    "у": "аас",
    "ы": "аас",
    "э": "ээс",
    "е": "ээс",
    "и": "ээс",
    "ү": "ээс",
    "о": "оос",
    "ё": "оос",
    "ө": "өөс",
}
_INSTRUMENTAL = {
    "а": "аар",
    "я": "аар",
    "у": "аар",
    "ы": "аар",
    "э": "ээр",
    "е": "ээр",
    "и": "ээр",
    "ү": "ээр",
    "о": "оор",
    "ё": "оор",
    "ө": "өөр",
}
_GENITIVE = {
    "а": "ын",
    "я": "ын",
    "у": "ын",
    "ы": "ын",
    "о": "ын",
    "ё": "ын",
    "э": "ийн",
    "е": "ийн",
    "и": "ийн",
    "ү": "ийн",
    "ө": "ийн",
}
_ACCUSATIVE = {
    "а": "ыг",
    "я": "ыг",
    "у": "ыг",
    "ы": "ыг",
    "о": "ыг",
    "ё": "ыг",
    "э": "ийг",
    "е": "ийг",
    "и": "ийг",
    "ү": "ийг",
    "ө": "ийг",
}
_COMITATIVE = {
    "а": "тай",
    "я": "тай",
    "у": "тай",
    "ы": "тай",
    "о": "той",
    "ё": "той",
    "э": "тэй",
    "е": "тэй",
    "и": "тэй",
    "ү": "тэй",
    "ө": "тэй",
}
_DIRECTIVE = {
    "а": "руу",
    "я": "руу",
    "у": "руу",
    "ы": "руу",
    "о": "руу",
    "ё": "руу",
    "э": "рүү",
    "е": "рүү",
    "и": "рүү",
    "ү": "рүү",
    "ө": "рүү",
}

_DATIVE_ND = {
    "а": "анд",
    "я": "анд",
    "у": "анд",
    "ы": "анд",
    "о": "онд",
    "ё": "онд",
    "э": "энд",
    "е": "энд",
    "и": "энд",
    "ө": "өнд",
    "ү": "өнд",
}
_ABLATIVE_N = {
    "а": "наас",
    "я": "наас",
    "у": "наас",
    "ы": "наас",
    "о": "ноос",
    "ё": "ноос",
    "э": "нээс",
    "е": "нээс",
    "и": "нээс",
    "ө": "нөөс",
    "ү": "нөөс",
}
_INSTRUMENTAL_N = {
    "а": "наар",
    "я": "наар",
    "у": "наар",
    "ы": "наар",
    "о": "ноор",
    "ё": "ноор",
    "э": "нээр",
    "е": "нээр",
    "и": "нээр",
    "ө": "нөөр",
    "ү": "нөөр",
}
_POSSESSIVE = {
    "а": "хаа",
    "я": "хаа",
    "у": "хаа",
    "ы": "хаа",
    "о": "хоо",
    "ё": "хоо",
    "э": "хээ",
    "е": "хээ",
    "и": "хээ",
    "ө": "хөө",
    "ү": "хөө",
}
_REFLEXIVE = {
    "а": "аа",
    "я": "аа",
    "у": "аа",
    "ы": "аа",
    "о": "оо",
    "ё": "оо",
    "э": "ээ",
    "е": "ээ",
    "и": "ээ",
    "ө": "өө",
    "ү": "өө",
}

_N_CONNECTING = frozenset({*_ABLATIVE_N.values(), *_INSTRUMENTAL_N.values()})

_SUFFIX_GROUPS: tuple[tuple[tuple[str, ...], dict[str, str]], ...] = (
    (("нөөс", "ноос", "нээс", "наас"), _ABLATIVE_N),
    (("нөөр", "ноор", "нээр", "наар"), _INSTRUMENTAL_N),
    (("өөс", "оос", "ээс", "аас"), _ABLATIVE),
    (("өөр", "оор", "ээр", "аар"), _INSTRUMENTAL),
    (("ийн", "ын"), _GENITIVE),
    (("ийг", "ыг"), _ACCUSATIVE),
    (("тэй", "тай", "той", "төй"), _COMITATIVE),
    (("рүү", "руу"), _DIRECTIVE),
)

_VERBAL_DATIVE = {
    "а": "ад",
    "я": "ад",
    "у": "ад",
    "ы": "ад",
    "о": "од",
    "ё": "од",
    "э": "эд",
    "е": "эд",
    "и": "эд",
    "ө": "өд",
    "ү": "өд",
}

_NOMINALIZERS = (
    ("лага", "лах"),
    ("лэг", "лэх"),
    ("лого", "лох"),
    ("лөг", "лөх"),
)

_PEEL_GROUPS: tuple[tuple[tuple[str, ...], dict[str, str]], ...] = (
    (tuple(dict.fromkeys(_POSSESSIVE.values())), _POSSESSIVE),
    (tuple(dict.fromkeys(_DATIVE_ND.values())), _DATIVE_ND),
    (tuple(dict.fromkeys(_ABLATIVE_N.values())), _ABLATIVE_N),
    (tuple(dict.fromkeys(_INSTRUMENTAL_N.values())), _INSTRUMENTAL_N),
    *_SUFFIX_GROUPS,
    (tuple(dict.fromkeys(_REFLEXIVE.values())), _REFLEXIVE),
)

_SHORT_GROUPS: tuple[tuple[tuple[str, ...], dict[str, str]], ...] = (
    (("өс", "ос", "эс", "ас"), _ABLATIVE),
    (("өр", "ор", "эр", "ар"), _INSTRUMENTAL),
)


def last_vowel(word: str) -> str | None:
    for ch in reversed(word.casefold()):
        if ch in "аэиоуөүяёеюы":
            return ch
    return None


def is_broken_case_form(word: str) -> bool:
    """Case spelling that a school rule would reject (гарчгыг, судалгааын)."""
    folded = word.casefold()
    if folded.endswith(("ааын", "ээийн", "ооын", "өөийн")):
        return True
    if len(folded) >= 4 and folded.endswith("ыг") and folded[-3] in "гжшч":
        return True
    if _kept_connecting_l_case(folded):
        return True
    return False


_DOUBLE_L_CASE_PAIRS: tuple[tuple[str, str], ...] = (
    ("лэлээр", "ллээр"),
    ("лэлээс", "ллээс"),
    ("лэлийн", "ллийн"),
    ("лэлийг", "ллийг"),
    ("лэлээ", "ллээ"),
    ("лалаар", "ллаар"),
    ("лалаас", "ллаас"),
    ("лалын", "ллын"),
    ("лалыг", "ллыг"),
    ("лалаа", "ллаа"),
    ("лолоор", "ллоор"),
    ("лолоос", "ллоос"),
    ("лөлөөр", "ллөөр"),
    ("лөлөөс", "ллөөс"),
)


def _kept_connecting_l_case(folded: str) -> str | None:
    """тэмүүлэлээр → тэмүүллээр when stem before -лэл/-лал ends in a vowel."""
    for wrong, right in _DOUBLE_L_CASE_PAIRS:
        if not folded.endswith(wrong) or len(folded) <= len(wrong) + 1:
            continue
        head = folded[: -len(wrong)]
        if head and head[-1:] in "аэиоуөүяёеюы":
            return head + right
    return None


def suggest_double_l_case(word: str, dictionary: DictionaryProvider) -> str | None:
    """Vowel + лал/лэл: connecting vowel drops before vowel-initial case (мэдээллээр)."""
    folded = word.casefold()
    candidate = _kept_connecting_l_case(folded)
    if not candidate or candidate == folded:
        return None
    # Base noun: тэмүү + лэл / мэдээ + лэл / дараа + лал
    for wrong, _right in _DOUBLE_L_CASE_PAIRS:
        if folded.endswith(wrong):
            base = folded[: -len(wrong)] + wrong[:3]
            break
    else:
        return None
    if (
        dictionary.contains(candidate)
        or dictionary.in_wordlist(candidate)
        or dictionary.contains(base)
        or dictionary.in_wordlist(base)
        or dictionary.wiki_frequency(base) > 0
        or dictionary.wiki_frequency(candidate) > 0
    ):
        return candidate
    return None


def drops_stem_i_before_cluster(original: str, candidate: str) -> bool:
    """баримтийн → бармтын: и does not drop before two consonants."""
    folded = original.casefold()
    other = candidate.casefold()
    vowels = "аэиоуөүяёеюы"
    for i, ch in enumerate(folded):
        if ch != "и" or i < 1 or i + 2 >= len(folded):
            continue
        if folded[i + 1] in vowels or folded[i + 2] in vowels:
            continue
        without = folded[:i] + folded[i + 1 :]
        if other == without or other.startswith(without[: max(4, i + 2)]):
            return True
    return False


def last_harmony_vowel(word: str) -> str | None:
    """и is transparent: баримт follows а, not the и before мт."""
    seen_i: str | None = None
    for ch in reversed(word.casefold()):
        if ch == "и":
            if seen_i is None:
                seen_i = ch
            continue
        if ch in "аэоуөүяёеюы":
            return ch
    return seen_i


def question_particle(word: str) -> str | None:
    vowel = last_vowel(word)
    if vowel in FRONT:
        return "үү"
    if vowel in BACK:
        return "уу"
    return None


def ve_particle(word: str) -> str | None:
    vowel = last_vowel(word)
    if vowel in FRONT:
        return "бэ"
    if vowel in BACK:
        return "вэ"
    return None


def suggest_suffix_harmony(word: str, dictionary: DictionaryProvider) -> str | None:
    folded = word.casefold()
    for group, mapping in _SUFFIX_GROUPS:
        matched = next(
            (suffix for suffix in sorted(group, key=len, reverse=True) if folded.endswith(suffix)),
            None,
        )
        if matched is None:
            continue
        # Genitive/accusative stems can be short (үе+ын → үеийн).
        min_stem = 2 if mapping in (_GENITIVE, _ACCUSATIVE) else 3
        if len(folded) - len(matched) < min_stem:
            continue
        stem = folded[: -len(matched)]
        if (mapping is _GENITIVE or mapping is _ACCUSATIVE) and stem[-1:] in "гжшчьи":
            continue
        wanted = mapping.get(last_harmony_vowel(stem) or last_vowel(stem) or "")
        if not wanted or wanted == matched:
            continue
        candidate = stem + wanted
        if dictionary.contains(candidate):
            return candidate
        if matched in _N_CONNECTING and _known_stem(stem, dictionary):
            return candidate
        # School -ы/-ий: front stem with wrong -ын/-ыг even if surface is rare.
        if (
            mapping in (_GENITIVE, _ACCUSATIVE)
            and wanted.startswith("ий")
            and _known_stem(stem, dictionary)
        ):
            return candidate
    return None


def suggest_palatal_case(word: str, dictionary: DictionaryProvider) -> str | None:
    """School -ы/-ий: after ж/ш/ч/ь/и (and soft г) use -ийн/-ийг.

    Never rewrite curated/established -ын/-ыг surfaces (сарын, даргын). Hunspell
    alone invents junk stems like «сарь»/«дарги» that used to force false
    сарийн/даргийн suggestions. Reverse those false -ийн forms back to curated -ын.
    """
    folded = word.casefold()
    # False soft-г: даргрийн → даргын, сарийн → сарын when -ын is curated literary.
    for wrong, right in (("ийг", "ыг"), ("ийн", "ын")):
        if not folded.endswith(wrong) or len(folded) < len(wrong) + 2:
            continue
        if dictionary.in_seed(folded) or dictionary.prefers_established(folded):
            continue
        stem = folded[: -len(wrong)]
        if stem[-1:] != "г":
            continue
        candidate = stem + right
        if candidate == folded:
            continue
        if not (
            dictionary.in_seed(candidate) or dictionary.prefers_established(candidate)
        ):
            continue
        # Real soft stems keep -ийн (анги→ангийн, цаг→цагийн).
        soft_i = stem + "и"
        if dictionary.in_seed(soft_i) or dictionary.in_wordlist(soft_i):
            continue
        if dictionary.in_seed(stem) and (
            dictionary.in_seed(stem + wrong) or dictionary.prefers_established(stem + wrong)
        ):
            continue
        return candidate
    # ямааниин → ямааны (extra н + ийн on a back long-vowel stem).
    if folded.endswith("ниин") and len(folded) >= 6:
        candidate = folded[:-4] + "ны"
        if dictionary.contains(candidate) or dictionary.in_wordlist(candidate):
            return candidate
    if folded.endswith("нииг") and len(folded) >= 6:
        candidate = folded[:-4] + "ныг"
        if dictionary.contains(candidate) or dictionary.in_wordlist(candidate):
            return candidate
    for wrong, right in (("ыг", "ийг"), ("ын", "ийн")):
        if not folded.endswith(wrong) or len(folded) < len(wrong) + 2:
            continue
        # Curated / frequent literary -ын/-ыг (сарын, даргын) must never be
        # rewritten. Do not use in_wordlist here — case expansions can pollute it.
        if dictionary.in_seed(folded) or dictionary.prefers_established(folded):
            return None
        stem = folded[: -len(wrong)]
        # сургуулын → сургуулийн only when «сургууль» is a curated soft lemma.
        # Hunspell-only phantoms like «сарь» must not rewrite «сарын».
        soft = stem + "ь"
        if dictionary.in_seed(soft) or dictionary.in_wordlist(soft):
            candidate = stem + right
            if candidate != folded:
                return candidate
        # Ending letters from the school chart: ж ч ш ь и, and soft г.
        if stem[-1:] not in "гжшчьи":
            continue
        candidate = stem + right
        if stem.endswith("ь"):
            candidate = stem[:-1] + right
        if candidate == folded:
            continue
        if stem[-1:] == "г":
            # Soft г → -ий when the -ий form is attested (цагын → цагийн), or the
            # -и stem / bare stem is curated (анги, цаг). Never trust Hunspell-only
            # «дарги» while «даргын» is already literary.
            if dictionary.contains(candidate) or dictionary.in_wordlist(candidate):
                return candidate
            soft_i = stem + "и"
            if dictionary.in_seed(soft_i) or dictionary.in_wordlist(soft_i):
                return candidate
            if dictionary.in_seed(stem) or dictionary.in_wordlist(stem):
                return candidate
            continue
        if (
            _known_stem(stem, dictionary)
            or _known_stem(stem.rstrip("ь"), dictionary)
            or dictionary.contains(candidate)
        ):
            return candidate
    return None


def suggest_short_case_suffix(word: str, dictionary: DictionaryProvider) -> str | None:
    folded = word.casefold()
    # Already a long suffix — handled elsewhere.
    if any(folded.endswith(suffix) for group, _ in _SUFFIX_GROUPS for suffix in group):
        return None
    for group, mapping in _SHORT_GROUPS:
        matched = next((suffix for suffix in group if folded.endswith(suffix)), None)
        if matched is None:
            continue
        if len(folded) - len(matched) < 3:
            continue
        stem = folded[: -len(matched)]
        wanted = mapping.get(last_vowel(stem) or "")
        if not wanted:
            continue
        candidate = stem + wanted
        if dictionary.contains(candidate):
            return candidate
    return None


def _known_stem(word: str, dictionary: DictionaryProvider) -> bool:
    return dictionary.contains(word) or dictionary.in_wordlist(word)


def _known_derived_stem(word: str, dictionary: DictionaryProvider) -> bool:
    """санаачлага ← санаачлах; keep Xлагатай when the verb exists."""
    for nom, verb_tail in _NOMINALIZERS:
        if word.endswith(nom) and len(word) > len(nom) + 2:
            if _known_stem(word[: -len(nom)] + verb_tail, dictionary):
                return True
    return False


def _peel_harmonic_suffix(folded: str) -> str | None:
    if len(folded) > 3 and folded.endswith("г"):
        stem = folded[:-1]
        if stem[-1:] in "н" or stem[-1:] in _VOWELS:
            return stem
    if len(folded) > 3 and folded.endswith("ны"):
        stem = folded[:-2]
        if stem[-1:] in "ндс" and last_vowel(stem) in BACK:
            return stem
    if len(folded) > 4 and folded.endswith("ний"):
        stem = folded[:-3]
        if stem[-1:] in "ндс" and last_vowel(stem) in FRONT:
            return stem
    if len(folded) > 4:
        for suffix in dict.fromkeys(_VERBAL_DATIVE.values()):
            if not folded.endswith(suffix):
                continue
            stem = folded[: -len(suffix)]
            if (
                stem.endswith("х")
                and len(stem) >= 4
                and _VERBAL_DATIVE.get(last_vowel(stem) or "") == suffix
            ):
                return stem
    options: list[tuple[str, dict[str, str]]] = []
    for group, mapping in _PEEL_GROUPS:
        for suffix in group:
            options.append((suffix, mapping))
    options.sort(key=lambda item: -len(item[0]))
    for suffix, mapping in options:
        if not folded.endswith(suffix) or len(folded) - len(suffix) < 2:
            continue
        stem = folded[: -len(suffix)]
        if (mapping is _GENITIVE or mapping is _ACCUSATIVE) and stem[-1:] in "гжшч":
            if suffix in ("ын", "ыг"):
                continue
            if suffix in ("ийн", "ийг"):
                return stem
        if mapping.get(last_vowel(stem) or "") == suffix:
            return stem
    return None


def is_regular_inflection(word: str, dictionary: DictionaryProvider) -> bool:
    """Known stem plus one or more matching school suffixes (усны, усанд, биеийнхээ)."""
    folded = word.casefold()
    # Keep-vowel …лэлээр / …лалаар is not a valid peel of a known …лэл/…лал stem.
    if _kept_connecting_l_case(folded):
        return False
    if _lah_correct_form(folded, dictionary) == folded:
        return True
    if _kept_x_reflexive(folded, dictionary):
        return True
    if is_literary_chih(folded, dictionary):
        return True
    remaining = folded
    peeled = False
    for _ in range(3):
        stem = _peel_harmonic_suffix(remaining)
        if stem is None:
            return False
        remaining = stem
        peeled = True
        if _known_stem(remaining, dictionary) or _known_derived_stem(remaining, dictionary):
            return True
    return peeled and (
        _known_stem(remaining, dictionary) or _known_derived_stem(remaining, dictionary)
    )


# Converb after с: school form is -аж/-эж/-ож/-өж, never bare -ч
# (хүсч → хүсэж, багасч → багасаж, босч → босож).
_SEJ_CONVERB = {
    "а": "аж",
    "я": "аж",
    "у": "аж",
    "ы": "аж",
    "ю": "аж",
    "о": "ож",
    "ё": "ож",
    "э": "эж",
    "е": "эж",
    "и": "эж",
    "ү": "эж",
    "ө": "өж",
}

_SEJ_INFINITIVE = {
    "а": "ах",
    "я": "ах",
    "у": "ах",
    "ы": "ах",
    "ю": "ах",
    "о": "ох",
    "ё": "ох",
    "э": "эх",
    "е": "эх",
    "и": "эх",
    "ү": "эх",
    "ө": "өх",
}

# Mistaken -сч on long-vowel verbs: сэргэсч → сэргээж (сэргээх).
# Base already ends in the stem vowel; lengthen by one more, then ж/х.
_LONG_SEJ_LENGTHEN = {
    "а": "а",
    "я": "а",
    "у": "а",
    "ы": "а",
    "ю": "а",
    "о": "о",
    "ё": "о",
    "э": "э",
    "е": "э",
    "и": "э",
    "ү": "э",
    "ө": "ө",
}


def suggest_sej_converb(word: str, dictionary: DictionaryProvider) -> str | None:
    """School fix for mistaken -сч converbs on any similar stem.

    хүсч→хүсэж, багасч→багасаж, сэргээсч→сэргээж, сэргэсч→сэргээж,
    бэлдэсч→бэлдэж, санасч→санаж, авасч→авч, уншсч→уншиж, ярьсч→ярьж.
    """
    folded = word.casefold()
    if not folded.endswith("сч") or len(folded) < 3:
        return None
    stem = folded[:-1]  # drop ч
    if not stem.endswith("с") or len(stem) < 2:
        return None
    base = stem[:-1]
    vowel = last_harmony_vowel(base) or last_vowel(base)
    vowels = "аэиоуөүяёеюы"

    def accept(candidate: str, *infinitives: str) -> str | None:
        if not candidate or candidate == folded:
            return None
        if not any(_known_stem(inf, dictionary) for inf in infinitives if inf):
            return None
        return candidate

    def attested(candidate: str) -> bool:
        return bool(
            dictionary.contains(candidate) or dictionary.in_wordlist(candidate)
        )

    # 1) Stem keeps с: хүсч→хүсэж, багасч→багасаж.
    sej = _SEJ_CONVERB.get(vowel or "")
    inf = _SEJ_INFINITIVE.get(vowel or "")
    if sej and inf:
        hit = accept(stem + sej, stem + inf)
        if hit:
            # Prefer base+ж when that verb is far more established
            # (оросч→орож, not rare оросож).
            if (
                len(base) >= 2
                and base[-1:] in vowels
                and _known_stem(base + "х", dictionary)
                and dictionary.wiki_frequency(base + "х")
                > dictionary.wiki_frequency(stem + inf)
            ):
                return base + "ж"
            return hit
        # Infinitive sometimes missing while school converb is attested (загасаж).
        cand = stem + sej
        if cand != folded and attested(cand) and len(stem) >= 4:
            if (
                len(base) >= 2
                and base[-1:] in vowels
                and _known_stem(base + "х", dictionary)
                and dictionary.wiki_frequency(base + "х")
                >= max(10, dictionary.wiki_frequency(cand))
            ):
                return base + "ж"
            return cand

    # 2) Long vowel already present: сэргээсч→сэргээж.
    if len(base) >= 4 and base.endswith(("аа", "ээ", "оо", "өө")):
        hit = accept(base + "ж", base + "х")
        if hit:
            return hit

    # 3) авах/өгөх-type first: авасч→авч, өгөсч→өгч (short в/л/г stems only).
    if len(base) >= 3 and base[-1:] in vowels:
        shorter = base[:-1]
        short_ok = shorter and (
            shorter[-1:] in "вл"
            or (len(shorter) <= 2 and shorter[-1:] == "г")
        )
        if short_ok:
            for it in ("ах", "эх", "ох", "өх", "х"):
                if not _known_stem(shorter + it, dictionary):
                    continue
                for ct in ("ж", "ч"):
                    cand = shorter + ct
                    if cand != folded and attested(cand):
                        return cand
                hit = accept(shorter + "ч", shorter + it)
                if hit:
                    return hit

    # 4) Short vs lengthened vowel stem by infinitive frequency:
    #    сэргэсч→сэргээж (сэргээх ≫ сэргэх), болгосч→болгож (болгох ≫ болгоох).
    if len(base) >= 3 and base[-1:] in vowels:
        ranked: list[tuple[int, str]] = []
        if _known_stem(base + "х", dictionary):
            ranked.append((dictionary.wiki_frequency(base + "х"), base + "ж"))
        extra = _LONG_SEJ_LENGTHEN.get(vowel or "")
        if extra:
            long_stem = base + extra
            if _known_stem(long_stem + "х", dictionary):
                ranked.append(
                    (dictionary.wiki_frequency(long_stem + "х"), long_stem + "ж")
                )
        if ranked:
            ranked.sort(key=lambda item: (-item[0], len(item[1])))
            return ranked[0][1]

    # 5) Soft-sign stem: ярьсч→ярьж (ярих).
    if len(base) >= 3 and base.endswith("ь"):
        hard = base[:-1]
        for it in ("их", "эх", "ах", "ох", "өх", "х"):
            if not _known_stem(hard + it, dictionary):
                continue
            for cand in (base + "ж", hard + "иж", hard + "ж"):
                if cand != folded and attested(cand):
                    return cand
            return base + "ж"

    # 6) Consonant-final stem: уншсч→уншиж, явсч→явж, авсч→авч.
    if len(base) >= 2 and base[-1:] not in vowels + "ь":
        if any(
            _known_stem(base + tail, dictionary)
            for tail in ("их", "эх", "ах", "ох", "өх", "х")
        ):
            for candidate in (
                base + "иж",
                base + "эж",
                base + "аж",
                base + "ож",
                base + "өж",
                base + "ж",
                base + "ч",
            ):
                if candidate != folded and attested(candidate):
                    return candidate
            for it, ct in (
                ("их", "иж"),
                ("эх", "эж"),
                ("ах", "аж"),
                ("ох", "ож"),
                ("өх", "өж"),
                ("х", "ж"),
            ):
                if _known_stem(base + it, dictionary):
                    if base[-1:] in "вл" and attested(base + "ч"):
                        return base + "ч"
                    return base + ct
    return None


# Completive -чих- (toli.gov.mn §37: Явчих → явчхаад).
# Vowel-initial tails drop и (чих+аад → чхаад). Consonant tails keep и (чихсан).
_CHIH_VOWEL_TAILS = ("аад", "ээд", "оод", "өөд")
_CHIH_CONS_TAILS = ("сан", "сэн", "сон", "сөн", "лаа", "лээ", "лоо", "лөө")
_CHIH_SPOKEN_TAILS = _CHIH_VOWEL_TAILS + _CHIH_CONS_TAILS


def _chih_stem_has_verb(stem: str, dictionary: DictionaryProvider) -> bool:
    """True when stem belongs to a known verb (яв←явах, хий←хийх, бич←бичих)."""
    if len(stem) < 2:
        return False
    # хийх, байх, очих — stem already ends before х.
    if _known_stem(stem + "х", dictionary):
        return True
    return any(
        _known_stem(stem + tail, dictionary) for tail in ("ах", "эх", "ох", "өх", "их")
    )


def is_literary_chih(word: str, dictionary: DictionaryProvider) -> bool:
    """True for official -чих- surface forms (явчхаад, үзчихсэн) on a known verb.

    Vowel tails use -чх- (явчхаад); consonant tails keep -чих- (явчихсан).
    The non-standard -чихаад is NOT literary — suggest_chih_spoken rewrites it.
    """
    folded = word.casefold()
    for tail in _CHIH_VOWEL_TAILS:
        if not folded.endswith(tail) or len(folded) < len(tail) + 4:
            continue
        body = folded[: -len(tail)]
        if not body.endswith("чх"):
            continue
        stem = body[: -len("чх")]
        if _chih_stem_has_verb(stem, dictionary):
            return True
    for tail in _CHIH_CONS_TAILS:
        if not folded.endswith(tail) or len(folded) < len(tail) + 5:
            continue
        body = folded[: -len(tail)]
        if not body.endswith("чих"):
            continue
        stem = body[: -len("чих")]
        if _chih_stem_has_verb(stem, dictionary):
            return True
    return False


def suggest_chih_spoken(word: str, dictionary: DictionaryProvider) -> str | None:
    """Fix spoken/wrong -чих- forms to toli spelling (явчаад/явчихаад → явчхаад)."""
    folded = word.casefold()

    # Non-standard -чихаад → -чхаад (и must drop before vowel-initial -аад).
    for tail in _CHIH_VOWEL_TAILS:
        if not folded.endswith(tail) or len(folded) < len(tail) + 5:
            continue
        body = folded[: -len(tail)]
        if not body.endswith("чих"):
            continue
        stem = body[: -len("чих")]
        if not _chih_stem_has_verb(stem, dictionary):
            continue
        candidate = stem + "чх" + tail
        if candidate != folded:
            return candidate

    # Spoken -чаад (х dropped) → -чхаад.
    for tail in _CHIH_VOWEL_TAILS:
        if not folded.endswith(tail) or len(folded) < len(tail) + 3:
            continue
        body = folded[: -len(tail)]
        if body.endswith("чх") or body.endswith("чих"):
            continue
        if not body.endswith("ч"):
            continue
        stem = body[:-1]
        if not _chih_stem_has_verb(stem, dictionary):
            continue
        candidate = stem + "чх" + tail
        if candidate != folded:
            return candidate

    # Spoken -чсан/-члээ → -чихсан/-чихлээ (consonant tails keep и).
    for tail in _CHIH_CONS_TAILS:
        if not folded.endswith(tail) or len(folded) < len(tail) + 3:
            continue
        body = folded[: -len(tail)]
        if body.endswith("чих"):
            continue
        if not body.endswith("ч"):
            continue
        stem = body[:-1]
        if not _chih_stem_has_verb(stem, dictionary):
            continue
        candidate = stem + "чих" + tail
        if candidate != folded:
            return candidate
    return None


def suggest_niy_genitive(word: str, dictionary: DictionaryProvider) -> str | None:
    """Vowel/consonant stem genitive is -ийн/-ын, not -ний/-ны."""
    folded = word.casefold()
    tail = ""
    core = folded
    for poss in ("хөө", "хоо", "хээ", "хаа"):
        if core.endswith(poss) and len(core) > len(poss) + 2:
            tail = poss
            core = core[: -len(poss)]
            break
    for wrong, right in (
        ("ааын", "ааны"),
        ("ээийн", "ээний"),
        ("ооын", "ооны"),
        ("өөийн", "өөний"),
    ):
        if core.endswith(wrong) and len(core) > len(wrong) + 1:
            candidate = core[: -len(wrong)] + right + tail
            if candidate != folded:
                return candidate
    for wrong in ("ний", "ны"):
        idx = core.rfind(wrong)
        if idx < 2 or idx + len(wrong) != len(core):
            continue
        stem = core[:idx]
        if not _known_stem(stem, dictionary):
            continue
        if stem[-1:] in "ндс":
            continue
        if stem.endswith(("аа", "ээ", "оо", "өө")):
            vowel = last_harmony_vowel(stem) or last_vowel(stem)
            wanted = "ний" if vowel in FRONT else "ны" if vowel in BACK else None
            if not wanted or wanted == wrong:
                continue
            candidate = stem + wanted + tail
            if candidate != folded:
                return candidate
            continue
        vowel = last_harmony_vowel(stem) or last_vowel(stem)
        wanted = "ийн" if vowel in FRONT else "ын" if vowel in BACK else None
        if not wanted:
            continue
        candidate = stem + wanted + tail
        # Stem-known is enough — full form need not be listed (биений → биеийн).
        if candidate != folded:
            return candidate
    return None


def suggest_negative_gui(word: str, dictionary: DictionaryProvider) -> str | None:
    """Negation is -гүй (ү), not -гуй."""
    folded = word.casefold()
    if not folded.endswith("гуй") or len(folded) < 6:
        return None
    candidate = folded[:-3] + "гүй"
    if dictionary.contains(candidate):
        return candidate
    return None


_VOWELS = "аэиоуөүяёеюы"

_I_DROP_GROUPS: tuple[tuple[tuple[str, ...], dict[str, str]], ...] = (
    (("өөс", "оос", "ээс", "аас"), _ABLATIVE),
    (("өөр", "оор", "ээр", "аар"), _INSTRUMENTAL),
    (("ийн", "ын"), _GENITIVE),
    (("ийг", "ыг"), _ACCUSATIVE),
    (("өө", "оо", "ээ", "аа"), _REFLEXIVE),
)


def suggest_i_drop(word: str, dictionary: DictionaryProvider) -> str | None:
    """Last-syllable и drops before a vowel-initial suffix if the stem is a known word."""
    folded = word.casefold()
    for wrong, right in (("иноо", "ноо"), ("инээ", "нээ"), ("инөө", "нөө"), ("инаа", "наа")):
        if not folded.endswith(wrong) or len(folded) < len(wrong) + 2:
            continue
        candidate = folded[: -len(wrong)] + right
        if dictionary.contains(candidate) or dictionary.in_wordlist(candidate):
            return candidate
    for group, mapping in _I_DROP_GROUPS:
        matched = next(
            (suffix for suffix in sorted(group, key=len, reverse=True) if folded.endswith(suffix)),
            None,
        )
        if matched is None or len(folded) - len(matched) < 3:
            continue
        stem = folded[: -len(matched)]
        if not stem[-1:].isalpha() or stem[-1] in _VOWELS:
            continue
        i_at = stem.rfind("и")
        if i_at != len(stem) - 2:
            continue
        if any(ch in _VOWELS for ch in stem[i_at + 1 :]):
            continue
        if not any(ch in _VOWELS for ch in stem[:i_at]):
            continue
        if not (dictionary.contains(stem) or dictionary.in_wordlist(stem)):
            continue
        dropped = stem[:i_at] + stem[i_at + 1 :]
        if not dropped or dropped[-1] in _VOWELS:
            continue
        if dropped[-1] in "гжшч" and mapping in (_GENITIVE, _ACCUSATIVE):
            wanted = "ийн" if mapping is _GENITIVE else "ийг"
        else:
            wanted = mapping.get(last_harmony_vowel(dropped) or last_vowel(dropped) or "") or matched
        candidate = dropped + wanted
        if candidate != folded:
            return candidate
    return None


# -лах/-лэх verbs: school -л placement (resonant → vowel after л; obstruent → before л).
# туслах → тусалдаг; батлах → баталдаг; номлох → номлодог (not номолдог).
_LAH_VERBS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("лах", "а", ("даг", "сан", "вал", "на", "ж")),
    ("лэх", "э", ("дэг", "сэн", "вэл", "нэ", "ж")),
    ("лох", "о", ("дог", "сон", "вол", "но", "ж")),
    ("лөх", "ө", ("дөг", "сөн", "вөл", "нө", "ж")),
)
# School chart: м н г л б в р → vowel AFTER л; ц ж з с д т ш ч х → vowel BEFORE л.
_RESONANT_FOR_L = frozenset("мнлбврг")
_OBSTRUENT_FOR_L = frozenset("цжзсдтшчх")


def _lah_infinitive_known(stem: str, vowel: str, dictionary: DictionaryProvider) -> bool:
    return _known_stem(stem + "л" + vowel + "х", dictionary) or _known_stem(
        stem + vowel + "л" + "х", dictionary
    )


def _lah_correct_form(folded: str, dictionary: DictionaryProvider) -> str | None:
    """School form of a -лах verb plus -даг/-сан/-ж/-на, or the word itself if already right."""
    for lax, vowel, suffixes in _LAH_VERBS:
        for suffix in suffixes:
            if not folded.endswith(suffix) or len(folded) < len(suffix) + 4:
                continue
            body = folded[: -len(suffix)]
            # Correct resonant order: stem + л + vowel (номлодог).
            if body.endswith("л" + vowel) and len(body) >= 3:
                stem = body[: -len("л" + vowel)]
                if len(stem) >= 2 and stem[-1:] in _RESONANT_FOR_L and _lah_infinitive_known(
                    stem, vowel, dictionary
                ):
                    return folded
                # Vowel stem: дууладаг → дуулдаг (drop the connector vowel).
                if len(stem) >= 2 and stem[-1:] in _VOWELS and _known_stem(
                    stem + "л" + vowel + "х", dictionary
                ):
                    candidate = stem + "л" + suffix
                    if candidate != folded:
                        return candidate
                    return folded
            # Correct / target obstruent order: stem + vowel + л (баталдаг).
            if body.endswith(vowel + "л") and len(body) >= 3:
                stem = body[: -len(vowel + "л")]
                if len(stem) >= 2 and stem[-1:] in _OBSTRUENT_FOR_L and _lah_infinitive_known(
                    stem, vowel, dictionary
                ):
                    return folded
                # Wrong resonant order номолдог → номлодог.
                if len(stem) >= 2 and stem[-1:] in _RESONANT_FOR_L and _lah_infinitive_known(
                    stem, vowel, dictionary
                ):
                    return stem + "л" + vowel + suffix
            # Wrong obstruent order батладаг → баталдаг.
            if body.endswith("л" + vowel) and len(body) >= 3:
                stem = body[: -len("л" + vowel)]
                if len(stem) >= 2 and stem[-1:] in _OBSTRUENT_FOR_L and _lah_infinitive_known(
                    stem, vowel, dictionary
                ):
                    return stem + vowel + "л" + suffix
    return None


def suggest_lah_verb(word: str, dictionary: DictionaryProvider) -> str | None:
    """батладаг → баталдаг, номолдог → номлодог, тусладаг → тусалдаг."""
    folded = word.casefold()
    correct = _lah_correct_form(folded, dictionary)
    if correct and correct != folded:
        return correct
    return None


def suggest_l_verb_stem(word: str, dictionary: DictionaryProvider) -> str | None:
    """Bare -л stems: батла→батал, тосла→тосол, зөвөл→зөвлө, номол→номло."""
    folded = word.casefold()
    after_map = {"ла": "а", "лэ": "э", "ло": "о", "лө": "ө"}
    before_map = {"ал": "а", "эл": "э", "ол": "о", "өл": "ө"}
    # Obstruent + лV (wrong order / wrong vowel) → Vл.
    for tail, _hint in after_map.items():
        if not folded.endswith(tail) or len(folded) <= len(tail) + 1:
            continue
        stem = folded[: -len(tail)]
        if stem[-1:] not in _OBSTRUENT_FOR_L:
            continue
        for vowel in "аэоө":
            if _lah_infinitive_known(stem, vowel, dictionary):
                candidate = stem + vowel + "л"
                if candidate != folded:
                    return candidate
    # Resonant + Vл (wrong order) → лV.
    for tail, _hint in before_map.items():
        if not folded.endswith(tail) or len(folded) <= len(tail) + 1:
            continue
        stem = folded[: -len(tail)]
        if stem[-1:] not in _RESONANT_FOR_L:
            continue
        for vowel in "аэоө":
            if _lah_infinitive_known(stem, vowel, dictionary):
                candidate = stem + "л" + vowel
                if candidate != folded:
                    return candidate
    return None

_X_CONNECT_VOWELS = "аэиоуөү"
_X_SUFFIX_GROUPS: tuple[tuple[tuple[str, ...], dict[str, str] | None], ...] = (
    (("хөөр", "хоор", "хээр", "хаар"), _INSTRUMENTAL),
    (("хөөс", "хоос", "хээс", "хаас"), _ABLATIVE),
    (("хөд", "ход", "хэд", "хад"), _VERBAL_DATIVE),
    (("хгүй",), None),
)


_X_REFLEXIVE = {
    "а": "хдаа",
    "я": "хдаа",
    "у": "хдаа",
    "ы": "хдаа",
    "э": "хдээ",
    "е": "хдээ",
    "и": "хдээ",
    "о": "хдоо",
    "ё": "хдоо",
    "ө": "хдөө",
    "ү": "хдөө",
}


def suggest_vowel_before_x(word: str, dictionary: DictionaryProvider) -> str | None:
    """Verb х is written after a vowel: байгуулхаар → байгуулахаар.

    Never rewrite curated/established lemmas, and never treat a known noun that
    ends in «х» plus case/гүй as a missing-vowel verb form:

      эрхгүй → not эрэхгүй
      эрхээр → not эрэхээр
      цонхоор → not цонохоор
      өрхөөс → not өрөхөөс
    """
    folded = word.casefold()
    # Curated / frequent surface forms win over the verb-х school rewrite.
    if dictionary.in_seed(folded) or dictionary.in_wordlist(folded):
        return None
    if dictionary.prefers_established(folded):
        return None

    def _is_known_x_noun(before: str) -> bool:
        """True when «before + х» is a curated noun (эрх, цонх, өрх, …)."""
        if len(before) < 1 or before[-1:] in _VOWELS:
            return False
        noun = before + "х"
        return dictionary.in_seed(noun) or dictionary.in_wordlist(noun)

    matched = next(
        (
            tail
            for tail in ("хдөө", "хдоо", "хдээ", "хдаа")
            if folded.endswith(tail) and len(folded) - len(tail) >= 2
        ),
        None,
    )
    if matched:
        before = folded[: -len(matched)]
        if before[-1:] not in _VOWELS and before[-1:].isalpha() and not _is_known_x_noun(before):
            found: list[str] = []
            for vowel in _X_CONNECT_VOWELS:
                infinitive = before + vowel + "х"
                if not _known_stem(infinitive, dictionary):
                    continue
                wanted = _X_REFLEXIVE.get(
                    last_harmony_vowel(infinitive) or last_vowel(infinitive) or ""
                )
                if not wanted:
                    continue
                candidate = before + vowel + wanted
                if candidate != folded:
                    found.append(candidate)
            if found:
                known = [item for item in found if dictionary.contains(item)]
                return (known or found)[0]
    for tails, mapping in _X_SUFFIX_GROUPS:
        matched = next(
            (tail for tail in sorted(tails, key=len, reverse=True) if folded.endswith(tail)),
            None,
        )
        if matched is None or len(folded) - len(matched) < 2:
            continue
        before = folded[: -len(matched)]
        if before[-1:] in _VOWELS or not before[-1:].isalpha():
            continue
        # Noun ending in х + гүй/case (эрхгүй, эрхээр, цонхоор) — not verb-х.
        if _is_known_x_noun(before):
            continue
        found: list[str] = []
        for vowel in _X_CONNECT_VOWELS:
            infinitive = before + vowel + "х"
            if not _known_stem(infinitive, dictionary):
                continue
            if mapping is None:
                candidate = before + vowel + matched
            else:
                ending = mapping.get(
                    last_harmony_vowel(infinitive) or last_vowel(infinitive) or ""
                )
                if not ending:
                    continue
                candidate = infinitive + ending
            if candidate != folded:
                found.append(candidate)
        if not found:
            continue
        known = [item for item in found if dictionary.contains(item)]
        return (known or found)[0]
    return None


def _allowed_x_reflexive(infinitive: str) -> set[str]:
    """-хдаа/-хдээ/-хдоо/-хдөө follows stem harmony (и is transparent)."""
    vowel = last_harmony_vowel(infinitive) or last_vowel(infinitive) or ""
    wanted = _X_REFLEXIVE.get(vowel)
    return {wanted} if wanted else set()


def _kept_x_reflexive(folded: str, dictionary: DictionaryProvider) -> bool:
    matched = next(
        (
            tail
            for tail in ("хдөө", "хдоо", "хдээ", "хдаа")
            if folded.endswith(tail) and len(folded) > len(tail) + 1
        ),
        None,
    )
    if matched is None:
        return False
    infinitive = folded[: -len(matched)] + "х"
    return _known_stem(infinitive, dictionary) and matched in _allowed_x_reflexive(infinitive)


def suggest_x_reflexive(word: str, dictionary: DictionaryProvider) -> str | None:
    """When-doing -хдаа/-хдээ/-хдоо/-хдөө follows stem harmony (и transparent)."""
    folded = word.casefold()
    matched = next(
        (
            tail
            for tail in ("хдөө", "хдоо", "хдээ", "хдаа")
            if folded.endswith(tail) and len(folded) > len(tail) + 1
        ),
        None,
    )
    if matched is None:
        return None
    stem = folded[: -len(matched)]
    infinitive = stem + "х"
    if not _known_stem(infinitive, dictionary):
        return None
    if matched in _allowed_x_reflexive(infinitive):
        return None
    vowel = last_harmony_vowel(infinitive) or last_vowel(infinitive) or ""
    wanted = _X_REFLEXIVE.get(vowel)
    if not wanted or wanted == matched:
        return None
    return stem + wanted


_PLURAL_TAILS = (
    "ийг",
    "ыг",
    "ийн",
    "ын",
    "аас",
    "ээс",
    "оос",
    "өөс",
    "тай",
    "тэй",
    "той",
    "хээ",
    "хаа",
    "хоо",
    "хөө",
    "нд",
)

_AGENT_PLURAL = (
    ("тэнгүүд", "тнүүд"),
    ("тангууд", "тнууд"),
    ("тонгүүд", "тнууд"),
    ("төнгүүд", "тнүүд"),
    ("тэнгууд", "тнүүд"),
    ("тангүүд", "тнууд"),
    ("тонгууд", "тнууд"),
    ("төнгууд", "тнүүд"),
    ("тнгүүд", "тнүүд"),
    ("тнгууд", "тнууд"),
    ("тэнүүд", "тнүүд"),
    ("танууд", "тнууд"),
    ("тонууд", "тнууд"),
    ("төнүүд", "тнүүд"),
)


def _split_plural_tail(folded: str) -> tuple[str, str]:
    core = folded
    tail = ""
    for _ in range(2):
        matched = next(
            (
                item
                for item in sorted(_PLURAL_TAILS, key=len, reverse=True)
                if core.endswith(item) and len(core) - len(item) >= 4
            ),
            None,
        )
        if matched is None:
            break
        tail = matched + tail
        core = core[: -len(matched)]
    return core, tail


def suggest_n_plural(word: str, dictionary: DictionaryProvider) -> str | None:
    """-тан/-тэн nouns drop the last vowel in the plural (ажилтангууд → ажилтнууд)."""
    folded = word.casefold()
    core, tail = _split_plural_tail(folded)
    for wrong, right in _AGENT_PLURAL:
        if not core.endswith(wrong) or len(core) < len(wrong) + 2:
            continue
        noun = core[: -len(wrong)] + wrong[:3]
        candidate = core[: -len(wrong)] + right + tail
        if candidate == folded:
            continue
        if _known_stem(noun, dictionary) or _known_stem(candidate, dictionary) or dictionary.contains(
            core[: -len(wrong)] + right
        ):
            return candidate
    return None


# -тан/-тэн nouns also drop а/э before vowel-initial case endings (ажилтаны → ажилтны).
_AGENT_CASE = (
    ("таныг", "тныг"),
    ("тэнийг", "тнийг"),
    ("танаас", "тнаас"),
    ("тэнээс", "тнээс"),
    ("танаар", "тнаар"),
    ("тэнээр", "тнээр"),
    ("таны", "тны"),
    ("тэний", "тний"),
)


def suggest_agent_case(word: str, dictionary: DictionaryProvider) -> str | None:
    """Keep -тан/-тэн vowel drop on genitive/accusative/ablative/instrumental."""
    folded = word.casefold()
    for wrong, right in _AGENT_CASE:
        if not folded.endswith(wrong) or len(folded) < len(wrong) + 2:
            continue
        stem = folded[: -len(wrong)]
        noun = stem + wrong[:3]  # …тан / …тэн
        candidate = stem + right
        if candidate == folded:
            continue
        if (
            dictionary.in_wordlist(candidate)
            or dictionary.in_seed(candidate)
            or dictionary.contains(candidate)
            or dictionary.in_seed(noun)
            or dictionary.in_wordlist(noun)
            or dictionary.contains(noun)
        ):
            return candidate
    return None


def suggest_n_plural_g(word: str, dictionary: DictionaryProvider) -> str | None:
    """Other н-stems take -гууд/-гүүд (дүнүүд → дүнгүүд)."""
    folded = word.casefold()
    core, tail = _split_plural_tail(folded)
    if core.endswith("үүд"):
        suffix = "үүд"
    elif core.endswith("ууд"):
        suffix = "ууд"
    else:
        return None
    stem = core[: -len(suffix)]
    if not stem.endswith("н") or stem.endswith(("тан", "тэн", "тон", "төн", "тн")):
        return None
    candidate = stem + "г" + suffix
    if candidate == core:
        return None
    if dictionary.contains(candidate) or dictionary.in_wordlist(candidate):
        return candidate + tail
    return None


def suggest_plural_harmony(word: str, dictionary: DictionaryProvider) -> str | None:
    """Plural -ууд/-үүд follows the last stem vowel."""
    folded = word.casefold()
    if folded.endswith("үүд"):
        matched, other = "үүд", "ууд"
    elif folded.endswith("ууд"):
        matched, other = "ууд", "үүд"
    else:
        return None
    if len(folded) < 6:
        return None
    stem = folded[: -len(matched)]
    vowel = last_vowel(stem)
    wanted = "үүд" if vowel in FRONT else "ууд" if vowel in BACK else None
    if not wanted or wanted == matched:
        return None
    candidate = stem + wanted
    if dictionary.contains(candidate):
        return candidate
    return None


def suggest_drop_soft_sign(word: str, dictionary: DictionaryProvider) -> str | None:
    """Drop ь when the dictionary form is written without it (дурьдах → дурдах)."""
    folded = word.casefold()
    if "ь" not in folded or len(folded) < 5:
        return None
    start = 0
    while True:
        idx = folded.find("ь", start)
        if idx < 0:
            break
        candidate = folded[:idx] + folded[idx + 1 :]
        if len(candidate) >= 4 and (
            dictionary.contains(candidate) or dictionary.in_wordlist(candidate)
        ):
            return candidate
        # аньхад → анхад → анхаад: drop ь then lengthen the last stem vowel.
        if len(candidate) >= 4 and candidate[-1:] not in _VOWELS:
            vowel = last_harmony_vowel(candidate[:-1]) or last_vowel(candidate[:-1])
            if vowel:
                elongated = candidate[:-1] + vowel + candidate[-1]
                if elongated != folded and (
                    dictionary.contains(elongated) or dictionary.in_wordlist(elongated)
                ):
                    return elongated
        start = idx + 1
    return _suggest_moved_soft_sign(folded, dictionary)


def _suggest_moved_soft_sign(folded: str, dictionary: DictionaryProvider) -> str | None:
    """комьпютер → компьютер: ь sits next to the wrong letter."""
    idx = folded.find("ь")
    while idx >= 0:
        if idx + 1 < len(folded):
            swapped = folded[:idx] + folded[idx + 1] + "ь" + folded[idx + 2 :]
            if swapped != folded and (
                dictionary.contains(swapped) or dictionary.in_wordlist(swapped)
            ):
                return swapped
        if idx > 0:
            swapped = folded[: idx - 1] + "ь" + folded[idx - 1] + folded[idx + 1 :]
            if swapped != folded and (
                dictionary.contains(swapped) or dictionary.in_wordlist(swapped)
            ):
                return swapped
        idx = folded.find("ь", idx + 1)
    return None


def suggest_soft_sign_dative(word: str, dictionary: DictionaryProvider) -> str | None:
    """After ь the dative is -д, not -т (сургуульт → сургуульд)."""
    folded = word.casefold()
    if not folded.endswith("ьт") or len(folded) < 5:
        return None
    candidate = folded[:-1] + "д"
    if dictionary.contains(candidate):
        return candidate
    return None


def suggest_soft_sign_genitive(word: str, dictionary: DictionaryProvider) -> str | None:
    """After ь the genitive/accusative is -ийн/-ийг (сургуульын → сургуулийн)."""
    folded = word.casefold()
    for wrong, right in (("ьын", "ийн"), ("ьыг", "ийг")):
        if not folded.endswith(wrong) or len(folded) < 5:
            continue
        candidate = folded[: -len(wrong)] + right
        if dictionary.contains(candidate):
            return candidate
    return None


def _verb_stem_for_separator(stem: str, dictionary: DictionaryProvider) -> bool:
    if len(stem) < 2:
        return False
    if _known_stem(stem + "х", dictionary):
        return True
    return any(_known_stem(stem + tail, dictionary) for tail in ("ах", "эх", "ох", "өх", "их"))


def suggest_separator_ye(word: str, dictionary: DictionaryProvider) -> str | None:
    """Тусгаарлагч ъ/ь: авя→авъя, хүсе→хүсье; авья→авъя when ь-form is unattested."""
    folded = word.casefold()
    # Unattested ь on back stems before я/ё → ъ (авья → авъя). Keep attested цохьё.
    if folded.endswith(("ья", "ьё")) and len(folded) >= 4 and not dictionary.contains(folded):
        stem = folded[:-2]
        particle = folded[-1]
        if (
            stem
            and stem[-1:] not in _VOWELS
            and stem[-1:] not in "ьъ"
            and (last_harmony_vowel(stem) or last_vowel(stem)) in BACK
        ):
            candidate = stem + "ъ" + particle
            if candidate != folded and (
                dictionary.contains(candidate) or _verb_stem_for_separator(stem, dictionary)
            ):
                return candidate
    # Wrong ъ on front-vowel stems before е → ь.
    if folded.endswith("ъе") and len(folded) >= 4:
        stem = folded[:-2]
        if (
            stem
            and stem[-1:] not in _VOWELS
            and (last_harmony_vowel(stem) or last_vowel(stem)) in FRONT
        ):
            candidate = stem + "ье"
            if candidate != folded and (
                dictionary.contains(candidate) or _verb_stem_for_separator(stem, dictionary)
            ):
                return candidate
    # Missing separator before я/ё/е.
    if len(folded) >= 3 and folded[-1:] in "яёе":
        particle = folded[-1]
        stem = folded[:-1]
        if not stem or stem[-1:] in _VOWELS or stem[-1:] in "ьъ":
            return None
        vowel = last_harmony_vowel(stem) or last_vowel(stem)
        if particle in "яё" and vowel in BACK:
            candidate = stem + "ъ" + particle
        elif particle == "е" and vowel in FRONT:
            candidate = stem + "ь" + particle
        else:
            return None
        if dictionary.contains(candidate) or _verb_stem_for_separator(stem, dictionary):
            return candidate
    return None
