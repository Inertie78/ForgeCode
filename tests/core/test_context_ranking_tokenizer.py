# tests/core/test_context_ranking_tokenizer.py

"""Tests for core.context.ranking.tokenizer."""

from __future__ import annotations

import pytest

from forgecode.core.context.ranking.tokenizer import tokenize_code

# -------------------------------------------------------------------
# Basic behavior
# -------------------------------------------------------------------


class TestBasic:
    def test_empty_string(self):
        assert tokenize_code("") == []

    def test_whitespace_only(self):
        assert tokenize_code("   \n\t  ") == []

    def test_single_word(self):
        assert tokenize_code("hello") == ["hello"]

    def test_lowercase(self):
        assert tokenize_code("HELLO") == ["hello"]

    def test_mixed_case_word_is_lowercased(self):
        assert tokenize_code("Hello") == ["hello"]

    def test_multiple_words_preserve_order(self):
        assert tokenize_code("foo bar baz") == ["foo", "bar", "baz"]

    def test_duplicates_preserved(self):
        # BM25 needs term frequencies.
        assert tokenize_code("foo foo bar") == ["foo", "foo", "bar"]

    def test_punctuation_splits(self):
        result = tokenize_code("foo.bar,baz;qux")
        assert result == ["foo", "bar", "baz", "qux"]

    def test_slashes_and_quotes_split(self):
        result = tokenize_code('path/to/"file"')
        assert result == ["path", "to", "file"]

    def test_never_raises_on_garbage(self):
        for content in ["\x00\x01", "😀", "日本語", "\r\n\r\n"]:
            # Must not raise, whatever the input.
            assert isinstance(tokenize_code(content), list)


# -------------------------------------------------------------------
# Min token length
# -------------------------------------------------------------------


class TestMinLength:
    def test_single_char_tokens_dropped(self):
        assert tokenize_code("a b c") == []

    def test_two_char_tokens_kept(self):
        assert tokenize_code("ab cd") == ["ab", "cd"]

    def test_single_char_digits_dropped(self):
        # 1 is length 1 -> dropped.
        assert tokenize_code("1 2 3") == []

    def test_two_char_digits_kept(self):
        assert tokenize_code("42 7 200") == ["42", "200"]

    def test_mixed_short_and_long(self):
        assert tokenize_code("a foobar x baz") == ["foobar", "baz"]


# -------------------------------------------------------------------
# snake_case and CamelCase
# -------------------------------------------------------------------


class TestSnakeCase:
    def test_simple_snake(self):
        assert tokenize_code("user_id") == ["user", "id"]

    def test_multi_part_snake(self):
        assert tokenize_code("get_user_by_id") == ["get", "user", "by", "id"]

    def test_leading_underscore(self):
        # Leading/trailing underscores are separators.
        assert tokenize_code("_private") == ["private"]

    def test_trailing_underscore(self):
        assert tokenize_code("name_") == ["name"]

    def test_double_underscore(self):
        assert tokenize_code("__init__") == ["init"]


class TestCamelCase:
    def test_lower_to_upper_boundary(self):
        assert tokenize_code("getUserName") == ["get", "user", "name"]

    def test_single_word_camel(self):
        assert tokenize_code("getUser") == ["get", "user"]

    def test_upper_run_then_word(self):
        # HTTPServer -> HTTP | Server
        assert tokenize_code("HTTPServer") == ["http", "server"]

    def test_all_caps_kept_as_one_token(self):
        # HTTP has no internal boundary -> stays as one token.
        assert tokenize_code("HTTP") == ["http"]

    def test_digits_in_camel(self):
        # foo2Bar -> foo2 | Bar (digit before uppercase is a boundary)
        assert tokenize_code("foo2Bar") == ["foo2", "bar"]

    def test_leading_caps_single(self):
        assert tokenize_code("User") == ["user"]

    def test_mixed_camel_snake(self):
        assert tokenize_code("get_userName") == ["get", "user", "name"]


# -------------------------------------------------------------------
# Digits
# -------------------------------------------------------------------


class TestDigits:
    def test_two_digit_number_kept(self):
        assert tokenize_code("42") == ["42"]

    def test_three_digit_number_kept(self):
        assert tokenize_code("404") == ["404"]

    def test_number_with_letters(self):
        assert tokenize_code("error404") == ["error404"]

    def test_version_number_short_digits_dropped(self):
        # "0" and "1" are length 1 -> dropped per the min-length rule.
        # "v2" is length 2 -> kept.
        assert tokenize_code("v2_0_1") == ["v2"]

    def test_version_number_long_digits_kept(self):
        # Digits >= 2 chars survive: version 10.20.30 gives
        # three tokens of length 2.
        assert tokenize_code("v10_20_30") == ["v10", "20", "30"]


# -------------------------------------------------------------------
# Realistic code samples
# -------------------------------------------------------------------


class TestRealisticCode:
    def test_python_def(self):
        text = "def get_user(user_id: int) -> User:"
        tokens = tokenize_code(text)
        assert "def" in tokens
        assert "get" in tokens
        assert "user" in tokens
        assert "id" in tokens
        assert "int" in tokens
        # Return type annotation also tokenized.
        assert "user" in tokens

    def test_import_statement(self):
        tokens = tokenize_code("from pathlib import Path")
        assert tokens == ["from", "pathlib", "import", "path"]

    def test_class_declaration(self):
        tokens = tokenize_code("class HTTPServer(BaseHTTPRequestHandler):")
        assert "class" in tokens
        assert "http" in tokens
        assert "server" in tokens
        assert "base" in tokens
        assert "request" in tokens
        assert "handler" in tokens

    def test_comment_is_tokenized(self):
        tokens = tokenize_code("# TODO: fix the auth bug")
        assert "todo" in tokens
        assert "fix" in tokens
        assert "the" in tokens
        assert "auth" in tokens
        assert "bug" in tokens

    def test_string_literal_is_tokenized(self):
        tokens = tokenize_code('msg = "user not found"')
        assert "msg" in tokens
        assert "user" in tokens
        assert "not" in tokens
        assert "found" in tokens

    def test_fstring_is_tokenized(self):
        tokens = tokenize_code('f"Hello {user_name}"')
        assert "hello" in tokens
        assert "user" in tokens
        assert "name" in tokens


# -------------------------------------------------------------------
# Unicode
# -------------------------------------------------------------------


class TestUnicode:
    def test_greek_letters_kept(self):
        # Unicode letters are word characters, so they survive.
        result = tokenize_code("αβγ")
        assert result == ["αβγ"]

    def test_cjk_chars_dropped_below_min_length(self):
        # Each CJK char is a separate "word" for our regex? No —
        # \w includes CJK, so "日本語" is one chunk of length 3.
        result = tokenize_code("日本語")
        assert result == ["日本語"]

    def test_emoji_dropped(self):
        # Emojis are \W -> split, resulting in nothing.
        assert tokenize_code("😀") == []

    def test_mixed_ascii_unicode(self):
        tokens = tokenize_code("héllo wörld")
        assert tokens == ["héllo", "wörld"]


# -------------------------------------------------------------------
# Determinism
# -------------------------------------------------------------------


class TestDeterminism:
    def test_same_input_same_output(self):
        text = "def get_userName(id: int) -> User:"
        assert tokenize_code(text) == tokenize_code(text)

    @pytest.mark.parametrize(
        "text",
        [
            "",
            "foo",
            "getUserName",
            "user_id",
            "HTTPServer",
            "# comment",
            "42 404",
        ],
    )
    def test_always_returns_list(self, text):
        assert isinstance(tokenize_code(text), list)
