"""Normalize HTTP headers containing obs-fold continuation lines.

HTTP/1.1 (RFC 7230 section 3.2.4) allows a header field value to be split
across multiple lines by prefixing continuation lines with one or more
SP or HTAB characters.  Modern parsers are expected to unfold these into a
single logical line before interpreting the value.  This module performs
that unfolding and returns flat ``(name, value)`` pairs.

The unfolding rule implemented here is the one described in the RFC:
replace each obs-fold (the CRLF followed by the leading whitespace) with a
single SP, and strip leading/trailing whitespace from the assembled value.
We deliberately do NOT attempt to preserve the original byte-for-byte
whitespace: callers asking for normalization want a canonical value, and
trying to honour both "preserve" and "normalize" readings at once is how
libraries end up failing their own tests.
"""

from __future__ import annotations

from typing import Dict, Iterable, Iterator, List, Tuple

__all__ = ["fold_headers", "parse_headers"]

_SP = " "
_TAB = "\t"
_WHITESPACE = frozenset((_SP, _TAB))


def _split_lines(text: str) -> List[str]:
    """Split *text* into lines, tolerating CRLF, LF, and CR line endings.

    ``str.splitlines`` would also split on exotic separators such as
    form feed and vertical tab.  Header fields are not allowed to contain
    those, but treating them as line breaks would silently corrupt a
    value, so we split only on the byte sequences that actually terminate
    an HTTP line.
    """
    # Normalize CRLF first so a bare CR at the end of a CRLF pair is not
    # mistaken for a lone CR line terminator.
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    return normalized.split("\n")


def parse_headers(raw: str) -> List[Tuple[str, str]]:
    """Parse *raw* header block text into unfolded ``(name, value)`` pairs.

    The input is expected to be the header section of an HTTP message:
    one field per line, with optional obs-fold continuation lines that
    begin with SP or HTAB.  The final ``CRLF`` that ends the header
    section is optional; a trailing empty line is ignored.

    A continuation line that appears before any header field is a
    malformed message.  Rather than guessing, we treat such a line as a
    field with an empty name and the stripped text as its value; callers
    that care can detect the empty name.  This is a deliberate choice: it
    keeps the parser total (no exceptions for malformed input) while
    making the malformed case visible in the output.

    Returns a list of ``(name, value)`` tuples in the order they appeared.
    Names are returned as written (case preserved).  Values have their
    leading and trailing whitespace removed and any internal obs-fold
    replaced by a single space.
    """
    lines = _split_lines(raw)
    result: List[Tuple[str, str]] = []

    current_name: str | None = None
    current_parts: List[str] = []

    def flush() -> None:
        if current_name is None:
            return
        value = _SP.join(part for part in current_parts if part != "")
        value = value.strip(" \t")
        result.append((current_name, value))

    for line in lines:
        if line == "":
            # Blank line terminates the header section.
            flush()
            current_name = None
            current_parts = []
            break

        if line[0] in _WHITESPACE:
            # obs-fold continuation line.
            if current_name is None:
                # Continuation before any field: record it under an empty
                # name so the malformed structure is not silently lost.
                current_name = ""
                current_parts = [line.strip(" \t")]
            else:
                current_parts.append(line.strip(" \t"))
            continue

        # A new header field begins; flush the previous one.
        flush()
        current_name, _, value = line.partition(":")
        current_name = current_name.strip(" \t")
        current_parts = [value.strip(" \t")]

    flush()
    return result


def fold_headers(raw: str) -> Dict[str, str]:
    """Return a mapping of header name to unfolded value.

    This is the convenience wrapper over :func:`parse_headers` for
    callers that want a dictionary.  Because HTTP allows a field name to
    appear more than once, repeated names are joined with ``", "`` in
    the order they appeared, matching the list-combining rule in RFC
    7230 section 3.2.2.

    The mapping keys are the field names exactly as they appeared in the
    input, so ``Fold_Headers("X-Foo: 1") == {"X-Foo": "1"}`` but the
    caller remains responsible for case-insensitive comparison.
    """
    combined: Dict[str, str] = {}
    for name, value in parse_headers(raw):
        if name in combined:
            combined[name] = combined[name] + ", " + value
        else:
            combined[name] = value
    return combined
