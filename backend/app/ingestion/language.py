"""English / Kiswahili / mixed detection from function words. Pure, no model download.

Mchambuzi AI only needs to tell two languages apart, and their most frequent words do not overlap
("the, of, and" vs "na, ya, kwa, katika"). Accuracy is measured in ADR 0003.
"""

from __future__ import annotations

import re
from collections.abc import Iterable

from app.domain.enums import Language

_WORD = re.compile(r"[^\W\d_]+(?:'[^\W\d_]+)?", re.UNICODE)
_SENTENCE_END = re.compile(r"(?<=[.!?;:])\s+")

ENGLISH_WORDS = frozenset(
    """
    the of and to in is are was were be been being that this these those for with as by on at
    from which who whom whose it its their they them than or not but also have has had an a
    there here such into between among during after before while because however therefore thus
    most more less many few some all any each other both only very can could may might will
    would should must do does did what when where how why if then so up out about over under
    through within without our we he she his her you your one two three
    """.split()
)
SWAHILI_WORDS = frozenset(
    """
    na ya wa kwa za la katika ni kuwa cha vya kati hadi kutoka au lakini pia hii huu hizi hivi
    haya hayo ambao ambayo ambacho ambapo ambazo kama zaidi kuliko sana bado hata ili kwamba juu
    baada kabla miongoni huku wakati hiyo huo yake yao wao sisi mimi si siyo hakuna hakuwa
    pamoja tu kila bila ndani nje vile wala ingawa licha hasa kupitia tena yeye wewe ninyi yetu
    wetu wake zao zake lake mwa kwenye mbalimbali nyingi wengi baadhi kubwa ndogo moja mbili
    tatu nne tano mwaka asilimia utafiti hivyo
    """.split()
)
# A sentence counts as one language when the other has under this share of the votes.
SENTENCE_MAJORITY = 0.66
# A text is mixed when the minority language holds at least this share of the words.
MIXED_MINORITY_SHARE = 0.2
MIN_WORDS = 3


def words(text: str) -> list[str]:
    return [w.lower() for w in _WORD.findall(text)]


def detect_sentence(text: str) -> Language | None:
    """en or sw for one sentence; None when there is too little evidence."""
    tokens = words(text)
    if len(tokens) < MIN_WORDS:
        return None
    en = sum(t in ENGLISH_WORDS for t in tokens)
    sw = sum(t in SWAHILI_WORDS for t in tokens)
    if en + sw == 0:
        return _by_word_endings(tokens)
    if en / (en + sw) >= SENTENCE_MAJORITY:
        return Language.EN
    if sw / (en + sw) >= SENTENCE_MAJORITY:
        return Language.SW
    return _by_word_endings(tokens)


def detect_text(text: str, default: Language | None = None) -> Language | None:
    """en, sw or mixed for a paragraph or chunk, weighting each sentence by its word count."""
    counts = {Language.EN: 0, Language.SW: 0}
    for sentence in _SENTENCE_END.split(text):
        language = detect_sentence(sentence)
        if language is not None:
            counts[language] += len(words(sentence))
    return combine(counts.items(), default)


def combine(counts: Iterable[tuple[Language, int]], default: Language | None) -> Language | None:
    totals = dict(counts)
    en, sw = totals.get(Language.EN, 0), totals.get(Language.SW, 0)
    if en + sw == 0:
        return default
    if min(en, sw) / (en + sw) >= MIXED_MINORITY_SHARE:
        return Language.MIXED
    return Language.EN if en > sw else Language.SW


def _by_word_endings(tokens: list[str]) -> Language:
    # Kiswahili words almost always end in a vowel; English words often do not.
    vowel_final = sum(t[-1] in "aeiou" for t in tokens) / len(tokens)
    return Language.SW if vowel_final >= 0.75 else Language.EN
