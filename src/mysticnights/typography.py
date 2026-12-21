"""Locale-configured prose punctuation, separate from runtime encoding rules."""
from __future__ import annotations

import re
from typing import Mapping, Sequence

from .scripts import protected_tokens


class TypographyReviewError(ValueError):
    """Ambiguous punctuation, unbalanced quotes/brackets, or unverified markup."""


_INVISIBLE_TOKENS = re.compile(r"<(?:BR|END)>|\\[nrt]|\$n|\r\r\n|\r\n|\r|\n")
_INLINE_TOKENS = re.compile(
    r"<(?:O|X|T|S|R|L[123]|R[123]|START|SELECT)>|%%"
    r"|(?<!\d)%(?:\d+\$)?[-+ #0]*(?:\d+|\*)?(?:\.(?:\d+|\*))?(?:hh|ll|[hljztL])?[diuoxXfFeEgGaAcspn]"
    r"|\{\d+(?::[^{}]+)?\}"
)
_UNVERIFIED_MARKUP = re.compile(r"<[A-Za-z/!][^<>\r\n]*>|\{[A-Za-z_][^{}\r\n]*\}")
_LIST_RPAREN = re.compile(r"(?:^|[\s。！？!?])\d+\)")
_LIST_DOT_PREFIX = re.compile(r"(?:^|[\s。！？!?])\d+\.(?=\s)")
_BLANK_LINE_BREAK = re.compile(r"\n[ \t]*\n")
_LIST_LINE_BREAK = re.compile(r"\n(?=[ \t]*(?:\d+\.(?=\s)|\d+\)))")

_QUOTE_PAIRS = {"“": "”", "‘": "’", "「": "」", "『": "』", "《": "》", "〈": "〉"}
_BRACKET_PAIRS = {"（": "）", "(": ")", "【": "】", "[": "]", "｛": "｝"}
_OPEN_TO_CLOSE = {**_QUOTE_PAIRS, **_BRACKET_PAIRS}
_CLOSE_TO_OPEN = {close: opener for opener, close in _OPEN_TO_CLOSE.items()}
_VALID_ROLES = frozenset({"story", "dialogue", "other"})


def _visible_positions(text):
    """Visible text and original offsets, keeping engine-token edits explicit."""
    chars = list(text); positions = list(range(len(text)))
    for token in protected_tokens(text):
        start = ''.join(chars).find(token)
        if start >= 0:
            del chars[start:start+len(token)]
            del positions[start:start+len(token)]
    visible = ''.join(chars)
    first, end = len(visible)-len(visible.lstrip()), len(visible.rstrip())
    return visible[first:end], positions[first:end]


def _visible(text):
    return _visible_positions(text)[0]


def _has_clause_punctuation(text, policy):
    """Balanced enclosure delimiters are not clause punctuation; content is."""
    delimiters = {i for start, end, body in parenthetical_spans(text, policy) for i in (start, end)}
    return any(c in policy['internal_punctuation'] for i, c in enumerate(text) if i not in delimiters)


def _validate_sentence(visible, policy):
    period = policy["terminal_period"]
    for start, end, body in parenthetical_spans(visible, policy):
        if start == 0 and end == len(visible)-1:
            visible = body.strip()
            break
    if not visible:
        return
    has_period = visible.endswith(period)
    body = visible[:-len(period)] if has_period else visible
    if not has_period and visible[-1] in policy.get("alternative_endings", ""):
        return
    if has_period and not _has_clause_punctuation(body, policy):
        raise ValueError("System/description sentence without internal punctuation must omit the final period")
    if not has_period and _has_clause_punctuation(body, policy):
        raise ValueError("System/description sentence with internal punctuation must keep its final period")


def parenthetical_spans(text, policy):
    """Yield balanced enclosure interiors, including inline asides, not engine tags."""
    pairs = dict(policy.get("enclosure_pairs", [])); stack = []
    for i, char in enumerate(text):
        if char in pairs:
            stack.append((i, char))
        elif stack and char == pairs[stack[-1][1]]:
            start, left = stack.pop()
            yield start, i, text[start+len(left):i]


def _normalize_parenthetical_periods_once(text, policy):
    period = policy["terminal_period"]; changes = []
    for start, end, body in parenthetical_spans(text, policy):
        visible = _visible(body)
        if visible.endswith(period) and not _has_clause_punctuation(visible[:-len(period)], policy):
            position = end-len(period)
            if text[position:end] == period:changes.append(position)
    visible, positions = _visible_positions(text)
    if visible.endswith(period):
        body = visible[:-len(period)]
        if (any(start == 0 and end == len(body)-1 for start, end, inner in parenthetical_spans(body, policy))
                and not _has_clause_punctuation(body, policy)):
            changes.extend(positions[-len(period):])
    for position in sorted(changes, reverse=True):
        text = text[:position]+text[position+len(period):]
    return text


def normalize_parenthetical_periods(text, policy):
    """Explicit editor helper; nested asides settle before validating a build."""
    while True:
        changed = _normalize_parenthetical_periods_once(text, policy)
        if changed == text:
            return text
        text = changed


def normalize_conditional_periods(text, text_type, policy):
    """Explicit data-editor helper, never called to rewrite a build's inputs."""
    if policy.get('conditional_parentheticals'):
        text = normalize_parenthetical_periods(text, policy)
    visible, positions = _visible_positions(text)
    period = policy['terminal_period']
    if (text_type in policy.get('conditional_period_types', []) and visible.endswith(period)
            and not _has_clause_punctuation(visible[:-len(period)], policy)):
        for position in reversed(positions[-len(period):]):
            text = text[:position]+text[position+1:]
    return text


def _scrub_logical_tokens(text: str, literal_tokens: Sequence = ()) -> str:
    allowed = {p["target"] if isinstance(p, Mapping) else p for p in (literal_tokens or ()) if p}
    probe = text
    for literal in sorted(allowed, key=len, reverse=True):
        probe = probe.replace(literal, "字" * len(literal))
    probe = _INVISIBLE_TOKENS.sub(" ", probe)
    probe = _INLINE_TOKENS.sub("\ufffc", probe)
    bad = _UNVERIFIED_MARKUP.search(probe)
    if bad:
        raise TypographyReviewError(f"zh_style_review: unverified markup/control token {bad.group(0)!r}")
    visible = re.sub(r"<END>", "", text)
    visible = re.sub(r"<BR>|\\n|\$n|\r\r\n|\r\n|\r", "\n", visible)
    visible = re.sub(r"\\[rt]", " ", visible)
    return _INLINE_TOKENS.sub("\ufffc", visible)


def _unwrap_outer_enclosure(segment: str) -> str:
    while len(segment) >= 2:
        left, right = segment[0], segment[-1]
        if (left in _OPEN_TO_CLOSE and _OPEN_TO_CLOSE[left] == right) or (left == right and left in ('"', "'")):
            depth = 0
            matched_at_end = False
            for idx, ch in enumerate(segment):
                if left in ('"', "'"):
                    if ch == left:
                        depth = 1 - depth
                        if depth == 0 and idx < len(segment) - 1:
                            return segment
                        if depth == 0 and idx == len(segment) - 1:
                            matched_at_end = True
                else:
                    if ch == left:
                        depth += 1
                    elif ch == right:
                        depth -= 1
                        if depth == 0 and idx < len(segment) - 1:
                            return segment
                        if depth == 0 and idx == len(segment) - 1:
                            matched_at_end = True
            if matched_at_end:
                segment = segment[1:-1].strip()
                continue
        break
    return segment


def _has_clause_comma(body: str, commas: set[str]) -> bool:
    stack: list[str] = []
    n = len(body)
    for i, ch in enumerate(body):
        if ch == '"':
            if stack and stack[-1] == '"':
                stack.pop()
            else:
                stack.append('"')
            continue
        if ch == "'":
            if 0 < i < n - 1 and body[i - 1].isascii() and body[i - 1].isalpha() and body[i + 1].isascii() and body[i + 1].isalpha():
                continue
            if stack and stack[-1] == "'":
                stack.pop()
            else:
                stack.append("'")
            continue
        if ch in _QUOTE_PAIRS:
            stack.append(_QUOTE_PAIRS[ch])
        elif stack and ch == stack[-1]:
            stack.pop()
        elif not stack and ch in commas:
            return True
    return False


def _validate_logical_segment(segment: str, commas: set[str], period: str) -> None:
    segment = _unwrap_outer_enclosure(segment)
    if not segment:
        return
    if period and segment.endswith(period):
        if not _has_clause_comma(segment[:-len(period)], commas):
            raise ValueError("System/non-narrative sentence without comma or enumeration comma must omit trailing full stop")
    elif segment.endswith(".") and not segment.endswith(".."):
        body = segment[:-1]
        prev = body[-1] if body else ""
        if prev.isascii() and prev.isalnum():
            if not _has_clause_comma(body, commas):
                raise TypographyReviewError("zh_style_review: ambiguous ASCII/numeric terminal dot")
        elif not _has_clause_comma(body, commas):
            raise ValueError("System/non-narrative sentence without comma or enumeration comma must omit trailing period")


def _validate_logical_other(text: str, policy: Mapping, *, literal_tokens: Sequence = (), _scrubbed: bool = False) -> None:
    visible = text if _scrubbed else _scrub_logical_tokens(text, literal_tokens)
    commas = set(policy.get("clause_commas", "，,、"))
    period = policy.get("terminal_period", "。")
    list_rparens = {m.end() - 1 for m in _LIST_RPAREN.finditer(visible)}
    list_dots = {m.end() - 1 for m in _LIST_DOT_PREFIX.finditer(visible)}
    blank_breaks = {m.start() for m in _BLANK_LINE_BREAK.finditer(visible)}
    list_breaks = {m.start() for m in _LIST_LINE_BREAK.finditer(visible)}

    stack: list[tuple[str, int]] = []
    top_enclosures: list[tuple[int, int]] = []
    boundaries: list[int] = []
    n = len(visible)
    for i, ch in enumerate(visible):
        if ch == '"':
            if stack and stack[-1][0] == '"':
                _, start_idx = stack.pop()
                if not stack:
                    top_enclosures.append((start_idx + 1, i))
            else:
                stack.append(('"', i))
            continue
        if ch == "'":
            if 0 < i < n - 1 and visible[i - 1].isascii() and visible[i - 1].isalpha() and visible[i + 1].isascii() and visible[i + 1].isalpha():
                continue
            if stack and stack[-1][0] == "'":
                _, start_idx = stack.pop()
                if not stack:
                    top_enclosures.append((start_idx + 1, i))
            else:
                stack.append(("'", i))
            continue
        if ch in _OPEN_TO_CLOSE:
            stack.append((_OPEN_TO_CLOSE[ch], i))
            continue
        if ch in _CLOSE_TO_OPEN:
            if ch == ")" and i in list_rparens and (not stack or stack[-1][0] != ")"):
                continue
            if not stack or stack[-1][0] != ch:
                raise TypographyReviewError("zh_style_review: unbalanced quote or bracket")
            _, start_idx = stack.pop()
            if not stack:
                top_enclosures.append((start_idx + 1, i))
            continue
        if not stack:
            if ch == "\n" and (i in blank_breaks or i in list_breaks):
                boundaries.append(i + 1)
            elif ch in "。！？!?":
                j = i + 1
                while j < n and visible[j] in "！？!?":
                    j += 1
                if j == i + 1 or i == 0 or visible[i - 1] not in "！？!?":
                    boundaries.append(j)
            elif ch == ".":
                if i in list_dots:
                    continue
                if (i > 0 and visible[i - 1] == ".") or (i + 1 < n and visible[i + 1] == "."):
                    continue
                if 0 < i < n - 1 and visible[i - 1].isalnum() and visible[i + 1].isalnum():
                    continue
                prev = visible[i - 1] if i > 0 else ""
                nxt = visible[i + 1] if i + 1 < n else ""
                if prev and (ord(prev) >= 0x2E80 or prev == "\ufffc"):
                    boundaries.append(i + 1)
                elif prev.isascii() and prev.isalnum() and (not nxt or nxt.isspace()):
                    boundaries.append(i + 1)
    if stack:
        raise TypographyReviewError("zh_style_review: unbalanced quote or bracket")

    starts = [0] + boundaries
    ends = boundaries + [n]
    for a, b in zip(starts, ends):
        segment = visible[a:b].strip()
        if segment:
            _validate_logical_segment(segment, commas, period)

    for a, b in top_enclosures:
        inner = visible[a:b].strip()
        if inner and ((period and period in inner) or "." in inner):
            _validate_logical_other(inner, policy, _scrubbed=True)


def _resolve_spans(text: str, text_type: str, policy: Mapping, *,
                   text_role: str | None = None, spans: Sequence[Mapping] | None = None) -> tuple[Mapping, ...]:
    if spans is not None:
        if not isinstance(spans, (list, tuple)) or not spans:
            raise ValueError("text_spans must be a non-empty list")
        reconstructed = []
        for span in spans:
            if not isinstance(span, Mapping) or not isinstance(span.get("text"), str) or not span["text"]:
                raise ValueError("Invalid text_spans entry")
            role = span.get("text_role")
            if role == "unknown":
                raise ValueError("Unresolved unknown text_role")
            if role not in _VALID_ROLES:
                raise ValueError(f"Invalid text_role in span: {role!r}")
            reconstructed.append(span["text"])
        if "".join(reconstructed) != text:
            raise ValueError("Text spans do not reconstruct target verbatim")
        return tuple(spans)
    role = text_role
    if role is None:
        if text_type in policy.get("require_explicit_role_types", ()):
            raise ValueError(f"Explicit text_role or text_spans required for {text_type}")
        role = policy.get("role_by_text_type", {}).get(text_type)
        if role is None:
            raise ValueError(f"Unmapped text_type for role resolution: {text_type!r}")
    if role == "unknown":
        raise ValueError("Unresolved unknown text_role")
    if role not in _VALID_ROLES:
        raise ValueError(f"Invalid text_role: {role!r}")
    return ({"text": text, "text_role": role},)


def validate_text(text: str, text_type: str = "", policy: Mapping | None = None, *,
                  text_role: str | None = None, spans: Sequence[Mapping] | None = None,
                  literal_tokens: Sequence = (), entry_id: str | None = None) -> None:
    """Apply an explicit locale rule to localized text.

    Supports both the 2.1 logical-sentence/content-role mode (``sentence_mode == 'logical'``)
    and legacy whole-string conditional-period policies for backward compatibility.
    """
    policy = policy or {}
    no_line_start = policy.get("no_line_start", "")
    if no_line_start:
        for line in re.sub(r"<BR>|\r\r\n|\r\n|\r", "\n", text).split("\n")[1:]:
            cleaned = _INLINE_TOKENS.sub("\ufffc", re.sub(r"<END>", "", line)).lstrip()
            if cleaned and cleaned[0] in no_line_start:
                raise ValueError("Explicit line break leaves punctuation at line start")
    if policy.get("sentence_mode") == "logical":
        _scrub_logical_tokens(text, literal_tokens)
        exceptions = policy.get("approved_exceptions", {})
        if entry_id is not None and entry_id in exceptions:
            record = exceptions[entry_id]
            if (not isinstance(record, Mapping)
                    or not isinstance(record.get("reason"), str) or not record["reason"].strip()
                    or not isinstance(record.get("approved_by"), str) or not record["approved_by"].strip()):
                raise ValueError(f"Approved typography exception requires reason and approved_by: {entry_id}")
            _resolve_spans(text, text_type, policy, text_role=text_role, spans=spans)
            return
        resolved = _resolve_spans(text, text_type, policy, text_role=text_role, spans=spans)
        for span in resolved:
            if span["text_role"] == "other":
                _validate_logical_other(span["text"], policy, literal_tokens=literal_tokens)
        return
    if policy.get("conditional_parentheticals") and normalize_parenthetical_periods(text, policy) != text:
        raise ValueError("Parenthetical single sentence must omit the final period")
    if text_type in policy.get("conditional_period_types", []):
        _validate_sentence(_visible(text), policy)
