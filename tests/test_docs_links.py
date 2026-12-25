from scripts.check_docs_links import find_broken_links


def test_relative_markdown_links_and_anchors_are_valid(tmp_path):
    (tmp_path / "README.md").write_text("# Root\n", encoding="utf-8")
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "index.md").write_text(
        "[Root](../README.md#root) [External](https://example.com) [Anchor](#top)",
        encoding="utf-8",
    )

    assert find_broken_links(tmp_path, ("docs/index.md",)) == []


def test_missing_internal_link_is_reported(tmp_path):
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "index.md").write_text("[Missing](missing.md)", encoding="utf-8")

    errors = find_broken_links(tmp_path, ("docs/index.md",))

    assert len(errors) == 1
    assert "linked path does not exist" in errors[0]


def test_path_traversal_link_is_rejected(tmp_path):
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "index.md").write_text("[Outside](../../outside.md)", encoding="utf-8")

    errors = find_broken_links(tmp_path, ("docs/index.md",))

    assert len(errors) == 1
    assert "escapes repository root" in errors[0]


def test_missing_source_document_is_reported(tmp_path):
    errors = find_broken_links(tmp_path, ("docs/not-created.md",))

    assert errors == ["docs/not-created.md: source document does not exist"]


def test_repository_entrypoint_documents_have_no_broken_internal_links():
    from pathlib import Path

    repository_root = Path(__file__).resolve().parents[1]

    assert find_broken_links(repository_root) == []
