"""Tests for markdown export functionality."""

import pytest

from claude_code_transcripts import strip_ansi_codes


class TestStripAnsiCodes:
    """Tests for ANSI escape code stripping."""

    def test_strip_color_codes(self):
        """Test stripping basic color codes."""
        assert strip_ansi_codes("\x1b[31mred\x1b[0m") == "red"

    def test_strip_bold_codes(self):
        """Test stripping bold/bright codes."""
        assert strip_ansi_codes("\x1b[1mbold\x1b[0m") == "bold"

    def test_strip_multiple_colors(self):
        """Test stripping multiple color codes."""
        assert (
            strip_ansi_codes("\x1b[32mgreen\x1b[0m and \x1b[34mblue\x1b[0m")
            == "green and blue"
        )

    def test_strip_cursor_movement(self):
        """Test stripping cursor movement codes."""
        assert strip_ansi_codes("\x1b[2J\x1b[Hcontent") == "content"

    def test_strip_256_color(self):
        """Test stripping 256-color codes."""
        assert strip_ansi_codes("\x1b[38;5;196mred256\x1b[0m") == "red256"

    def test_strip_rgb_color(self):
        """Test stripping RGB color codes."""
        assert strip_ansi_codes("\x1b[38;2;255;0;0mrgb\x1b[0m") == "rgb"

    def test_strip_osc_sequences(self):
        """Test stripping OSC sequences (window titles)."""
        assert strip_ansi_codes("\x1b]0;My Title\x07content") == "content"

    def test_strip_bell_character(self):
        """Test stripping bell character."""
        assert strip_ansi_codes("alert\x07done") == "alertdone"

    def test_preserve_unicode(self):
        """Test that unicode characters are preserved."""
        assert (
            strip_ansi_codes("emoji \U0001f389 preserved")
            == "emoji \U0001f389 preserved"
        )

    def test_preserve_newlines(self):
        """Test that newlines are preserved."""
        assert strip_ansi_codes("line1\nline2\nline3") == "line1\nline2\nline3"

    def test_empty_string(self):
        """Test handling empty string."""
        assert strip_ansi_codes("") == ""

    def test_no_ansi_codes(self):
        """Test string without ANSI codes passes through."""
        assert strip_ansi_codes("plain text") == "plain text"

    def test_carriage_return_overwrite(self):
        """Test handling carriage return overwrites (progress bars)."""
        # Simple case: last content after \r wins
        assert strip_ansi_codes("loading...\rDone!      ") == "Done!"

    def test_carriage_return_multiline(self):
        """Test carriage returns don't affect other lines."""
        result = strip_ansi_codes("line1\nloading\rDone\nline3")
        assert "Done" in result
        assert "line1" in result
        assert "line3" in result
