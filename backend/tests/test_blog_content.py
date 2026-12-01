from app.services.blog_content import extract_tags, first_paragraph_summary, reading_time_minutes, rendered_markdown


def test_front_matter_tags_and_rendered_content_are_separated():
    content = '---\ntags: ["Python", "RAG"]\n---\n\n# Heading\n\nIntro paragraph. <!-- AUTHOR: confirm -->'

    assert extract_tags(content) == ["Python", "RAG"]
    rendered = rendered_markdown(content)
    assert "tags:" not in rendered
    assert "AUTHOR" not in rendered
    assert first_paragraph_summary(rendered) == "Intro paragraph."
    assert reading_time_minutes(content) == 1


def test_comma_separated_tags_and_escaped_comments_are_supported():
    content = "---\nTags: Security, PromptInjection, RAG\n---\n\nText \\<!-- AUTHOR: confirm --> stays clean."

    assert extract_tags(content) == ["Security", "PromptInjection", "RAG"]
    assert "AUTHOR" not in rendered_markdown(content)
