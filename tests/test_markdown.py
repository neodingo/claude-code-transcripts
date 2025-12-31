"""Tests for markdown export functionality."""

import pytest
from syrupy.extensions.single_file import SingleFileSnapshotExtension, WriteMode

from claude_code_transcripts import strip_ansi_codes


class MarkdownSnapshotExtension(SingleFileSnapshotExtension):
    """Snapshot extension that saves markdown files."""

    _write_mode = WriteMode.TEXT
    file_extension = "md"


@pytest.fixture
def snapshot_md(snapshot):
    """Fixture for markdown file snapshots."""
    return snapshot.use_extension(MarkdownSnapshotExtension)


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


from claude_code_transcripts import (
    render_user_message_markdown,
    render_assistant_message_markdown,
    render_tool_use_markdown,
    render_content_block_markdown,
)


class TestRenderUserMessageMarkdown:
    """Tests for user message markdown rendering."""

    def test_simple_text(self):
        """Test rendering simple text message."""
        message_data = {"content": "Hello, how are you?"}
        result = render_user_message_markdown(message_data)
        assert "Hello, how are you?" in result

    def test_array_content(self):
        """Test rendering array content format."""
        message_data = {"content": [{"type": "text", "text": "Array format message"}]}
        result = render_user_message_markdown(message_data)
        assert "Array format message" in result


class TestRenderAssistantMessageMarkdown:
    """Tests for assistant message markdown rendering."""

    def test_simple_text_block(self):
        """Test rendering text block."""
        message_data = {"content": [{"type": "text", "text": "Here is my response."}]}
        result = render_assistant_message_markdown(message_data)
        assert "Here is my response." in result

    def test_thinking_block(self):
        """Test rendering thinking block."""
        message_data = {
            "content": [{"type": "thinking", "thinking": "Let me think..."}]
        }
        result = render_assistant_message_markdown(message_data)
        assert "Thinking" in result
        assert "Let me think..." in result


class TestRenderToolUseMarkdown:
    """Tests for tool use markdown rendering."""

    def test_bash_tool(self, snapshot_md):
        """Test Bash tool rendering."""
        result = render_tool_use_markdown(
            "Bash", {"command": "ls -la", "description": "List files"}
        )
        assert result == snapshot_md

    def test_write_tool(self, snapshot_md):
        """Test Write tool rendering."""
        result = render_tool_use_markdown(
            "Write", {"file_path": "/path/to/file.py", "content": "print('hello')"}
        )
        assert result == snapshot_md

    def test_edit_tool(self, snapshot_md):
        """Test Edit tool rendering."""
        result = render_tool_use_markdown(
            "Edit",
            {
                "file_path": "/path/to/file.py",
                "old_string": "old code",
                "new_string": "new code",
            },
        )
        assert result == snapshot_md

    def test_generic_tool(self, snapshot_md):
        """Test generic tool rendering."""
        result = render_tool_use_markdown("CustomTool", {"param": "value"})
        assert result == snapshot_md


class TestRenderContentBlockMarkdown:
    """Tests for content block markdown rendering."""

    def test_text_block(self):
        """Test text block rendering."""
        block = {"type": "text", "text": "Some **markdown** text"}
        result = render_content_block_markdown(block)
        assert "Some **markdown** text" in result

    def test_tool_result_block(self):
        """Test tool result block rendering."""
        block = {"type": "tool_result", "content": "Command output here"}
        result = render_content_block_markdown(block)
        assert "Command output here" in result
        assert "```" in result  # Should be in code block

    def test_tool_result_with_ansi(self):
        """Test tool result strips ANSI codes."""
        block = {"type": "tool_result", "content": "\x1b[32mgreen\x1b[0m text"}
        result = render_content_block_markdown(block)
        assert "green text" in result
        assert "\x1b" not in result

    def test_image_block(self):
        """Test image block renders placeholder."""
        block = {
            "type": "image",
            "source": {"media_type": "image/png", "data": "base64data"},
        }
        result = render_content_block_markdown(block)
        assert "[Image: image/png]" in result


import tempfile
from pathlib import Path

from claude_code_transcripts import generate_markdown


class TestGenerateMarkdown:
    """Tests for single session markdown generation."""

    @pytest.fixture
    def output_dir(self):
        """Create a temporary output directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield Path(tmpdir)

    @pytest.fixture
    def sample_session_path(self):
        """Path to sample session fixture."""
        return Path(__file__).parent / "sample_session.json"

    def test_generates_index_md(self, sample_session_path, output_dir, snapshot_md):
        """Test index.md generation matches snapshot."""
        generate_markdown(sample_session_path, output_dir)
        index_md = (output_dir / "index.md").read_text(encoding="utf-8")
        assert index_md == snapshot_md

    def test_generates_page_001_md(self, sample_session_path, output_dir, snapshot_md):
        """Test page-001.md generation matches snapshot."""
        generate_markdown(sample_session_path, output_dir)
        page_md = (output_dir / "page-001.md").read_text(encoding="utf-8")
        assert page_md == snapshot_md

    def test_generates_page_002_md(self, sample_session_path, output_dir, snapshot_md):
        """Test page-002.md generation matches snapshot."""
        generate_markdown(sample_session_path, output_dir)
        page_md = (output_dir / "page-002.md").read_text(encoding="utf-8")
        assert page_md == snapshot_md

    def test_creates_output_directory(self, sample_session_path, output_dir):
        """Test that output directory is created."""
        target = output_dir / "subdir"
        generate_markdown(sample_session_path, target)
        assert target.exists()

    def test_creates_session_index(self, sample_session_path, output_dir):
        """Test that session index.md is created."""
        generate_markdown(sample_session_path, output_dir)
        assert (output_dir / "index.md").exists()

    def test_creates_page_files(self, sample_session_path, output_dir):
        """Test that page files are created."""
        generate_markdown(sample_session_path, output_dir)
        assert (output_dir / "page-001.md").exists()

    def test_page_has_navigation_header(self, sample_session_path, output_dir):
        """Test that pages have navigation header."""
        generate_markdown(sample_session_path, output_dir)
        page_content = (output_dir / "page-001.md").read_text()
        assert "[Session Index](./index.md)" in page_content

    def test_page_has_navigation_footer(self, sample_session_path, output_dir):
        """Test that pages have navigation footer."""
        generate_markdown(sample_session_path, output_dir)
        page_content = (output_dir / "page-001.md").read_text()
        assert "Session Index" in page_content

    def test_conversations_separated_by_rules(self, sample_session_path, output_dir):
        """Test that conversations are separated by horizontal rules."""
        generate_markdown(sample_session_path, output_dir)
        page_content = (output_dir / "page-001.md").read_text()
        assert "---" in page_content

    def test_user_messages_labeled(self, sample_session_path, output_dir):
        """Test that user messages are labeled."""
        generate_markdown(sample_session_path, output_dir)
        page_content = (output_dir / "page-001.md").read_text()
        assert "**User**" in page_content

    def test_assistant_messages_labeled(self, sample_session_path, output_dir):
        """Test that assistant messages are labeled."""
        generate_markdown(sample_session_path, output_dir)
        page_content = (output_dir / "page-001.md").read_text()
        assert "**Assistant**" in page_content

    def test_session_index_lists_pages(self, sample_session_path, output_dir):
        """Test that session index lists conversation pages."""
        generate_markdown(sample_session_path, output_dir)
        index_content = (output_dir / "index.md").read_text()
        assert "[Page 1](./page-001.md)" in index_content

    def test_session_index_has_conversation_previews(
        self, sample_session_path, output_dir
    ):
        """Test that session index shows conversation previews."""
        generate_markdown(sample_session_path, output_dir)
        index_content = (output_dir / "index.md").read_text()
        assert "Conversations" in index_content or "Page" in index_content

    def test_links_are_relative(self, sample_session_path, output_dir):
        """Test that all links use relative paths."""
        generate_markdown(sample_session_path, output_dir)
        page_content = (output_dir / "page-001.md").read_text()
        assert "file://" not in page_content
        assert "/Users/" not in page_content
        assert (
            "./" in page_content or "../" in page_content or "index.md" in page_content
        )


from claude_code_transcripts import generate_batch_markdown


class TestGenerateBatchMarkdown:
    """Tests for batch markdown archive generation."""

    @pytest.fixture
    def output_dir(self):
        """Create a temporary output directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield Path(tmpdir)

    @pytest.fixture
    def mock_projects_dir(self, tmp_path):
        """Create a mock Claude projects directory structure."""
        projects_dir = tmp_path / "projects"

        # Project 1 with 2 sessions
        # Use -home-user-projects-myproject so get_project_display_name returns "myproject"
        proj1 = projects_dir / "-home-user-projects-myproject"
        proj1.mkdir(parents=True)
        (proj1 / "session-001.jsonl").write_text(
            '{"type":"summary","summary":"First session"}\n'
            '{"type":"user","timestamp":"2025-01-01T10:00:00Z","message":{"content":"Hello project 1"}}\n'
            '{"type":"assistant","timestamp":"2025-01-01T10:00:01Z","message":{"content":[{"type":"text","text":"Hi there!"}]}}\n'
        )
        (proj1 / "session-002.jsonl").write_text(
            '{"type":"summary","summary":"Second session"}\n'
            '{"type":"user","timestamp":"2025-01-02T10:00:00Z","message":{"content":"Another prompt"}}\n'
            '{"type":"assistant","timestamp":"2025-01-02T10:00:01Z","message":{"content":[{"type":"text","text":"Response"}]}}\n'
        )

        # Project 2 with 1 session
        # Use -home-user-projects-otherproject so get_project_display_name returns "otherproject"
        proj2 = projects_dir / "-home-user-projects-otherproject"
        proj2.mkdir(parents=True)
        (proj2 / "session-003.jsonl").write_text(
            '{"type":"summary","summary":"Other project session"}\n'
            '{"type":"user","timestamp":"2025-01-03T10:00:00Z","message":{"content":"Other project prompt"}}\n'
            '{"type":"assistant","timestamp":"2025-01-03T10:00:01Z","message":{"content":[{"type":"text","text":"Other response"}]}}\n'
        )

        return projects_dir

    def test_creates_master_index(self, mock_projects_dir, output_dir):
        """Test that master index.md is created."""
        generate_batch_markdown(mock_projects_dir, output_dir)
        assert (output_dir / "index.md").exists()

    def test_creates_project_directories(self, mock_projects_dir, output_dir):
        """Test that project directories are created."""
        generate_batch_markdown(mock_projects_dir, output_dir)
        assert (output_dir / "myproject").exists()
        assert (output_dir / "otherproject").exists()

    def test_creates_project_indexes(self, mock_projects_dir, output_dir):
        """Test that project index.md files are created."""
        generate_batch_markdown(mock_projects_dir, output_dir)
        assert (output_dir / "myproject" / "index.md").exists()
        assert (output_dir / "otherproject" / "index.md").exists()

    def test_creates_session_directories(self, mock_projects_dir, output_dir):
        """Test that session directories are created."""
        generate_batch_markdown(mock_projects_dir, output_dir)
        assert (output_dir / "myproject" / "session-001").exists()
        assert (output_dir / "myproject" / "session-002").exists()

    def test_master_index_lists_projects(self, mock_projects_dir, output_dir):
        """Test that master index lists all projects."""
        generate_batch_markdown(mock_projects_dir, output_dir)
        index_content = (output_dir / "index.md").read_text()
        assert "[myproject]" in index_content
        assert "[otherproject]" in index_content

    def test_project_index_lists_sessions(self, mock_projects_dir, output_dir):
        """Test that project index lists sessions."""
        generate_batch_markdown(mock_projects_dir, output_dir)
        proj_index = (output_dir / "myproject" / "index.md").read_text()
        assert "session-001" in proj_index
        assert "session-002" in proj_index

    def test_links_between_levels(self, mock_projects_dir, output_dir):
        """Test that links between levels are correct."""
        generate_batch_markdown(mock_projects_dir, output_dir)

        # Master index links to projects
        master = (output_dir / "index.md").read_text()
        assert "(./myproject/index.md)" in master

        # Project index links back to master
        proj = (output_dir / "myproject" / "index.md").read_text()
        assert "(../index.md)" in proj

        # Session index links back to project
        session = (output_dir / "myproject" / "session-001" / "index.md").read_text()
        assert "(../index.md)" in session

    def test_returns_statistics(self, mock_projects_dir, output_dir):
        """Test that function returns statistics."""
        stats = generate_batch_markdown(mock_projects_dir, output_dir)
        assert stats["total_projects"] == 2
        assert stats["total_sessions"] == 3
        assert stats["output_dir"] == output_dir

    def test_handles_empty_source(self, tmp_path, output_dir):
        """Test handling of empty source directory."""
        empty_dir = tmp_path / "empty"
        empty_dir.mkdir()
        stats = generate_batch_markdown(empty_dir, output_dir)
        assert stats["total_projects"] == 0
        assert stats["total_sessions"] == 0


from click.testing import CliRunner

from claude_code_transcripts import cli


class TestMarkdownCLI:
    """Tests for markdown CLI options."""

    @pytest.fixture
    def sample_session_path(self):
        """Path to sample session fixture."""
        return Path(__file__).parent / "sample_session.json"

    def test_json_format_markdown(self, sample_session_path, tmp_path):
        """Test json command with --format markdown."""
        runner = CliRunner()
        result = runner.invoke(
            cli,
            [
                "json",
                str(sample_session_path),
                "-o",
                str(tmp_path),
                "--format",
                "markdown",
            ],
        )
        assert result.exit_code == 0
        assert (tmp_path / "index.md").exists()
        assert (tmp_path / "page-001.md").exists()
        assert not (tmp_path / "index.html").exists()

    def test_json_format_html_default(self, sample_session_path, tmp_path):
        """Test json command defaults to HTML format."""
        runner = CliRunner()
        result = runner.invoke(
            cli,
            ["json", str(sample_session_path), "-o", str(tmp_path)],
        )
        assert result.exit_code == 0
        assert (tmp_path / "index.html").exists()
        assert not (tmp_path / "index.md").exists()

    def test_all_format_markdown(self, tmp_path):
        """Test all command with --format markdown."""
        # Create mock projects structure
        # Directory name format: -home-user-projects-myproject -> displays as "myproject"
        projects_dir = (
            tmp_path / ".claude" / "projects" / "-home-user-projects-myproject"
        )
        projects_dir.mkdir(parents=True)
        (projects_dir / "session.jsonl").write_text(
            '{"type":"summary","summary":"Test"}\n'
            '{"type":"user","timestamp":"2025-01-01T00:00:00Z","message":{"content":"Hello"}}\n'
            '{"type":"assistant","timestamp":"2025-01-01T00:00:01Z","message":{"content":[{"type":"text","text":"Hi"}]}}\n'
        )

        output_dir = tmp_path / "output"

        runner = CliRunner()
        result = runner.invoke(
            cli,
            [
                "all",
                "-s",
                str(tmp_path / ".claude" / "projects"),
                "-o",
                str(output_dir),
                "--format",
                "markdown",
            ],
        )

        assert result.exit_code == 0
        assert (output_dir / "index.md").exists()
        assert (output_dir / "myproject" / "index.md").exists()


import re


class TestMarkdownLinkValidation:
    """Tests for validating links in generated markdown."""

    @pytest.fixture
    def output_dir(self):
        """Create a temporary output directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield Path(tmpdir)

    @pytest.fixture
    def sample_session_path(self):
        """Path to sample session fixture."""
        return Path(__file__).parent / "sample_session.json"

    def _extract_links(self, content):
        """Extract markdown links from content."""
        # Match [text](path) pattern
        return re.findall(r"\[([^\]]+)\]\(([^)]+)\)", content)

    def test_session_links_valid(self, sample_session_path, output_dir):
        """Test that all links in session markdown are valid."""
        generate_markdown(sample_session_path, output_dir)

        for md_file in output_dir.glob("*.md"):
            content = md_file.read_text()
            links = self._extract_links(content)

            for link_text, link_path in links:
                # Skip external links
                if link_path.startswith("http"):
                    continue

                # Resolve relative path
                target = (md_file.parent / link_path).resolve()

                # For parent directory links in single session, they won't exist
                # but should still be valid relative paths
                if "../" in link_path:
                    # Just verify it's a valid relative path format
                    assert link_path.endswith(".md") or link_path.endswith("/index.md")
                else:
                    # Local links should exist
                    assert (
                        target.exists()
                    ), f"Broken link in {md_file.name}: {link_path}"

    def test_batch_links_valid(self, tmp_path, output_dir):
        """Test that all links in batch markdown are valid."""
        # Create mock projects
        projects_dir = tmp_path / "projects"
        proj1 = projects_dir / "-home-user-projects-myproject"
        proj1.mkdir(parents=True)
        (proj1 / "session-001.jsonl").write_text(
            '{"type":"summary","summary":"Test"}\n'
            '{"type":"user","timestamp":"2025-01-01T00:00:00Z","message":{"content":"Hello"}}\n'
            '{"type":"assistant","timestamp":"2025-01-01T00:00:01Z","message":{"content":[{"type":"text","text":"Hi"}]}}\n'
        )

        generate_batch_markdown(projects_dir, output_dir)

        # Check all markdown files
        for md_file in output_dir.rglob("*.md"):
            content = md_file.read_text()
            links = self._extract_links(content)

            for link_text, link_path in links:
                if link_path.startswith("http"):
                    continue

                target = (md_file.parent / link_path).resolve()
                assert target.exists(), f"Broken link in {md_file}: {link_path}"

    def test_no_absolute_paths(self, sample_session_path, output_dir):
        """Test that no absolute file paths appear in markdown."""
        generate_markdown(sample_session_path, output_dir)

        for md_file in output_dir.glob("*.md"):
            content = md_file.read_text()
            # Should not have absolute paths
            assert "/Users/" not in content
            assert "/home/" not in content
            assert "C:\\" not in content
            assert "file://" not in content
