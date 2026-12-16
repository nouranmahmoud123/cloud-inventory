from cloud_inventory.analyzer import build_report
from cloud_inventory.reporters import render_html, render_markdown


def test_markdown_contains_summary_and_servers(servers):
    text = render_markdown(build_report(servers))
    assert "$153.58" in text
    assert "| db-01 | m5.large |" in text


def test_html_escapes_values(servers):
    servers[0].name = "<script>alert(1)</script>"
    html_text = render_html(build_report(servers))
    assert "<script>alert(1)</script>" not in html_text
    assert "&lt;script&gt;" in html_text
