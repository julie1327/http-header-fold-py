# http-header-fold-py

Normalize HTTP headers that use obs-fold continuation lines into flat
single-line ``(name, value)`` pairs.

```python
from http_header_fold_py import fold_headers, parse_headers

raw = (
    "Content-Type: text/plain\r\n"
    "X-Long: first part\r\n"
    "\tsecond part\r\n"
    "Set-Cookie: a=1\r\n"
    "Set-Cookie: b=2\r\n"
)

# Ordered list of pairs, obs-fold unfolded into single spaces.
print(parse_headers(raw))
# [('Content-Type', 'text/plain'), ('X-Long', 'first part second part'),
#  ('Set-Cookie', 'a=1'), ('Set-Cookie', 'b=2')]

# Convenience mapping.  Repeated names are joined with ", ".
print(fold_headers(raw))
# {'Content-Type': 'text/plain', 'X-Long': 'first part second part',
#  'Set-Cookie': 'a=1, b=2'}
```

## Why this exists

RFC 7230 section 3.2.4 lets a sender split a header value across several
lines by starting each continuation line with SP or HTAB.  Receivers are
supposed to unfold those lines before looking at the value, but a lot of
hand-rolled parsers do not, and the result is a value with embedded CRLF
and stray whitespace that breaks downstream comparisons.

This library does the unfolding and nothing else.  The trade-off is that
it does not try to preserve the original whitespace: every obs-fold is
replaced by a single space and the assembled value is stripped at both
ends.  Callers who need the raw bytes should not use this library.

## The awkward edge

A continuation line that appears before any header field is malformed.  A
parser cannot invent a field name for it, and raising an exception would
make the function unusable on the loosely-formed input it is meant to
handle.  Instead the line is returned as a pair with an empty name, so
the malformed structure is visible in the output rather than silently
dropped.  Callers that care can filter on ``name == ""``.

Line endings are accepted as CRLF, bare LF, or bare CR.  A blank line
ends the header section; anything after it is ignored.
