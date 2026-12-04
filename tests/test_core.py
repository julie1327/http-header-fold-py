import unittest

from http_header_fold_py import fold_headers, parse_headers


class ParseHeadersTests(unittest.TestCase):
    def test_single_header(self):
        self.assertEqual(parse_headers("Content-Type: text/plain\r\n"), [
            ("Content-Type", "text/plain"),
        ])

    def test_obs_fold_replaced_with_single_space(self):
        raw = "X-Long: first\r\n\tsecond\r\n third\r\n"
        self.assertEqual(parse_headers(raw), [("X-Long", "first second third")])

    def test_value_whitespace_is_trimmed(self):
        raw = "X-Pad:    lots of space   \r\n"
        self.assertEqual(parse_headers(raw), [("X-Pad", "lots of space")])

    def test_multiple_headers_preserve_order(self):
        raw = "A: 1\r\nB: 2\r\nC: 3\r\n"
        self.assertEqual(parse_headers(raw), [("A", "1"), ("B", "2"), ("C", "3")])

    def test_blank_line_terminates_header_section(self):
        raw = "A: 1\r\n\r\nbody that is not a header\r\n"
        self.assertEqual(parse_headers(raw), [("A", "1")])

    def test_bare_lf_line_endings(self):
        raw = "A: 1\nB: 2\n"
        self.assertEqual(parse_headers(raw), [("A", "1"), ("B", "2")])

    def test_bare_cr_line_endings(self):
        raw = "A: 1\rB: 2\r"
        self.assertEqual(parse_headers(raw), [("A", "1"), ("B", "2")])

    def test_continuation_before_any_field_is_reported_as_empty_name(self):
        raw = "  orphan\r\nA: 1\r\n"
        self.assertEqual(parse_headers(raw), [("", "orphan"), ("A", "1")])

    def test_empty_input(self):
        self.assertEqual(parse_headers(""), [])

    def test_header_with_empty_value(self):
        self.assertEqual(parse_headers("X-Empty:\r\n"), [("X-Empty", "")])

    def test_colon_inside_value_is_preserved(self):
        raw = "X-Time: 12:34:56\r\n"
        self.assertEqual(parse_headers(raw), [("X-Time", "12:34:56")])

    def test_fold_with_tabs_only(self):
        raw = "X-T: a\r\n\t\tb\r\n"
        self.assertEqual(parse_headers(raw), [("X-T", "a b")])


class FoldHeadersTests(unittest.TestCase):
    def test_simple_mapping(self):
        self.assertEqual(fold_headers("A: 1\r\nB: 2\r\n"), {"A": "1", "B": "2"})

    def test_repeated_names_are_joined_with_comma_space(self):
        raw = "Set-Cookie: a=1\r\nSet-Cookie: b=2\r\n"
        self.assertEqual(fold_headers(raw), {"Set-Cookie": "a=1, b=2"})

    def test_obs_fold_value(self):
        raw = "X-Long: first\r\n\tsecond\r\n"
        self.assertEqual(fold_headers(raw), {"X-Long": "first second"})

    def test_empty_input_is_empty_mapping(self):
        self.assertEqual(fold_headers(""), {})


if __name__ == "__main__":
    unittest.main()
