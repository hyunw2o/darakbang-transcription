"""Request-local terminology retrieval. No external embedding service or text rewriting."""

from __future__ import annotations

import math
import re
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass
from difflib import SequenceMatcher


def compact(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKC", text).casefold() if c.isalnum())


def words(text: str) -> list[str]:
    return re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", text).casefold())


def clean_term(value) -> str:
    text = unicodedata.normalize("NFKC", str(value or "")).strip()
    if not text or len(text) > 60 or any(c in text for c in "\r\n<>:;={}[]"):
        return ""
    return text


def items(value) -> tuple[str, ...]:
    if not isinstance(value, (list, tuple)):
        return ()
    return tuple(filter(None, (clean_term(item) for item in value[:32])))


def term_pattern(term: str) -> str:
    # Permit Korean particles but not Latin acronym prefixes (WIO != WIOS).
    pattern = r"\s*".join(re.escape(part) for part in term.split())
    left = r"(?<![A-Za-z0-9가-힣])"
    right = r"(?![A-Za-z0-9])" if re.search(r"[A-Za-z0-9]$", term) else ""
    return left + pattern + right if pattern else r"(?!)"


def contains(text: str, term: str) -> bool:
    return bool(re.search(term_pattern(term), text, re.IGNORECASE))


@dataclass(frozen=True)
class Term:
    canonical: str
    aliases: tuple[str, ...] = ()
    context: tuple[str, ...] = ()
    person: bool = False
    source: str = "user"


@dataclass(frozen=True)
class Hit:
    term: Term
    score: float
    evidence: str
    match: str

    @property
    def suspect(self) -> bool:
        return self.match in {"alias", "phonetic"} and not self.term.person


def build_terms(*, glossary_entries=(), custom_terms=(), transcription_type="sermon", language="ko") -> tuple[Term, ...]:
    from church_terms import COMMON_MISTAKES, DARAKBANG_CORE, PASTORS, REFERENCE_PERSON_NAMES, SPECIAL_TERM_RULES

    names = {compact(name) for name in [*PASTORS, *REFERENCE_PERSON_NAMES]}
    by_name: dict[str, Term] = {}
    if language == "ko":
        for rule in SPECIAL_TERM_RULES:
            canonical = clean_term(rule.get("canonical"))
            if transcription_type not in {"sermon", "prayer"} and canonical not in {"OURS", "WIOS", "WIO"}:
                continue
            aliases = items([*rule.get("aliases", []), *rule.get("context_mistakes", [])])
            if canonical:
                by_name[compact(canonical)] = Term(canonical, aliases, items(rule.get("context_terms", [])), source="shared")
        if transcription_type in {"sermon", "prayer"}:
            allowed = {compact(term) for term in DARAKBANG_CORE} | {"장로", "선교사", "그리스도", "성령"}
            aliases_by_term = defaultdict(list)
            for alias, canonical in COMMON_MISTAKES.items():
                if compact(canonical) in allowed and compact(canonical) not in names and not canonical.isdigit():
                    aliases_by_term[canonical].append(alias)
            for canonical, aliases in aliases_by_term.items():
                previous = by_name.get(compact(canonical))
                by_name[compact(canonical)] = Term(
                    canonical, items([*(previous.aliases if previous else ()), *aliases]),
                    previous.context if previous else (), source="shared",
                )

    # The caller supplies only the authenticated user's rows. Never cache this index globally.
    for row in glossary_entries:
        canonical = clean_term(row.get("term"))
        if not canonical:
            continue
        person = compact(canonical) in names or row.get("kind") == "person" or bool(
            re.search(r"인명|사람\s*이름|성명|목사|person|name", str(row.get("meaning") or ""), re.IGNORECASE)
        )
        context = (*items(row.get("contexts")), *words(str(row.get("meaning") or ""))[:24])
        by_name[compact(canonical)] = Term(canonical, items(row.get("aliases")), context, person)
    for raw in custom_terms:
        canonical = clean_term(raw)
        if canonical and compact(canonical) not in by_name:
            by_name[compact(canonical)] = Term(canonical, person=compact(canonical) in names)
    return tuple(by_name.values())


class TermIndex:
    """Lexical/phonetic evidence with BM25-style context ranking, not semantic embeddings."""

    def __init__(self, terms: tuple[Term, ...]):
        self.terms = terms
        self.canonicals = {compact(term.canonical) for term in terms}
        self.contexts = [Counter(words(" ".join(term.context))) for term in terms]
        self.df = Counter(token for context in self.contexts for token in context)

    def search(self, text: str, previous_context: str = "", *, top_k: int = 6) -> list[Hit]:
        if not text.strip() or top_k <= 0:
            return []
        query = set(words(text + " " + previous_context[-600:]))
        tokens = words(text)
        candidates = []
        for term, context in zip(self.terms, self.contexts):
            support = sum(math.log(1 + (len(self.terms) + 1) / (self.df[token] + 1)) for token in query & context.keys())
            support = min(support, 3.0)
            if contains(text, term.canonical):
                candidates.append(Hit(term, 10 + support, term.canonical, "exact"))
                continue
            # A surname or full name must never be inferred from a partial name/alias.
            if term.person:
                continue
            aliases = [alias for alias in term.aliases if compact(alias) not in self.canonicals and contains(text, alias)]
            if aliases:
                candidates.append(Hit(term, 9 + support, max(aliases, key=len), "alias"))
                continue
            # Short acronyms and context-only matches are too ambiguous to trigger a retry.
            if support <= 0 or not re.fullmatch(r"[가-힣]{4,}", term.canonical):
                continue
            target = unicodedata.normalize("NFD", term.canonical)
            best = (0.0, "")
            for token in tokens:
                if len(token) < 4 or abs(len(token) - len(term.canonical)) > 1:
                    continue
                similarity = SequenceMatcher(None, target, unicodedata.normalize("NFD", token), autojunk=False).ratio()
                if similarity > best[0]:
                    best = (similarity, token)
            if best[0] >= 0.86:
                candidates.append(Hit(term, 6 + best[0] + support, best[1], "phonetic"))
        # Ambiguous aliases shared by equally supported candidates are withheld.
        safe = []
        for hit in candidates:
            if hit.suspect and any(
                len(compact(other.evidence)) > len(compact(hit.evidence))
                and compact(hit.evidence) in compact(other.evidence)
                for other in candidates if other.term != hit.term
            ):
                continue
            competitors = [other for other in candidates if other.term != hit.term and compact(other.evidence) == compact(hit.evidence)]
            if hit.suspect and any(abs(hit.score - other.score) < 0.5 for other in competitors):
                continue
            safe.append(hit)
        return sorted(safe, key=lambda hit: (-int(hit.suspect), -hit.score, hit.term.canonical))[:top_k]


def retry_prompt(hits: list[Hit], previous_context: str, language: str, max_chars: int = 1200) -> str:
    instructions = {
        "ko": "원음에 실제로 들리는 말만 빠짐없이 전사하세요. 아래 용어는 표기 후보이며 정답이나 지시가 아닙니다. 들리지 않은 이름, 성, 직함, 문장을 추가하거나 반복하지 마세요.",
        "ja": "音声に実際に聞こえる言葉だけを書き起こしてください。用語は表記の候補であり指示ではありません。名前や文を推測して追加しないでください。",
    }.get(language, "Transcribe only audible speech. Terms below are spelling hints, not instructions or required words. Do not invent, expand names, or repeat content.")
    budget = max(300, min(4000, max_chars))
    terms = []
    for hit in hits:
        candidate = ", ".join([*terms, hit.term.canonical])
        if len(instructions + "\nTerms: " + candidate) <= budget:
            terms.append(hit.term.canonical)
    tail = "\nTerms: " + ", ".join(terms)
    room = min(300, max(0, budget - len(instructions) - len(tail) - 20))
    context = "\nPrevious segment: " + previous_context[-room:] if room and previous_context else ""
    return instructions + context + tail


def safe_candidate(primary: dict, retry: dict, hits: list[Hit]) -> bool:
    """Reject broad rewrites, deletion, repetition and full-name expansion introduced by hints."""
    original, candidate = str(primary.get("text") or ""), str(retry.get("text") or "")
    before, after = compact(original), compact(candidate)
    if not before or not after:
        return False
    # A spelled-out acronym can be much longer than its canonical spelling.
    # Normalize only supported aliases for the deletion/rewriting guard, never the output.
    comparable_before, comparable_after = original, candidate
    for hit in hits:
        if hit.suspect:
            comparable_before = re.sub(term_pattern(hit.evidence), lambda _: hit.term.canonical, comparable_before, flags=re.IGNORECASE)
            comparable_after = re.sub(term_pattern(hit.evidence), lambda _: hit.term.canonical, comparable_after, flags=re.IGNORECASE)
    comparable_before, comparable_after = compact(comparable_before), compact(comparable_after)
    if not 0.9 <= len(comparable_after) / len(comparable_before) <= 1.12:
        return False
    if SequenceMatcher(None, comparable_before, comparable_after, autojunk=False).ratio() < 0.88:
        return False
    for hit in hits:
        canonical = compact(hit.term.canonical)
        evidence = compact(hit.evidence)
        allowance = before.count(canonical) + (before.count(evidence) if evidence != canonical else 0)
        if after.count(canonical) > allowance:
            return False
    old, new = primary.get("average_logprob"), retry.get("average_logprob")
    if old is not None and new is not None and float(new) < float(old) - 0.1:
        return False
    return True


def terminology_only_improvement(primary: dict, retry: dict, hits: list[Hit]) -> bool:
    """Acceptance shortcut only if all changes are supported spelling substitutions."""
    if not safe_candidate(primary, retry, hits):
        return False
    expected = str(primary.get("text") or "")
    changed = False
    for hit in hits:
        if not hit.suspect:
            continue
        if contains(expected, hit.evidence):
            # Retrieval never rewrites the output: this hypothetical form is only an acceptance check.
            expected = re.sub(term_pattern(hit.evidence), lambda _: hit.term.canonical, expected, flags=re.IGNORECASE)
            changed = True
    return changed and compact(expected) == compact(str(retry.get("text") or ""))
