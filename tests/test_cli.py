import json

from cloud_inventory.cli import main


def test_writes_json_report_and_prints_summary(example_path, tmp_path, capsys):
    code = main([example_path, "--output-dir", str(tmp_path)])
    out = capsys.readouterr().out
    assert code == 0
    assert "Servers: 10  States: {'running': 7, 'stopped': 3}" in out
    assert "Estimated monthly cost: $153.58" in out
    assert "Warning (missing_env_tag): test-01" in out
    assert "Warning (unknown_type): legacy-01" in out
    report = json.loads((tmp_path / "report.json").read_text(encoding="utf-8"))
    assert report["monthly_cost"] == 153.58


def test_output_dir_comes_from_environment_variable(example_path, tmp_path, monkeypatch):
    monkeypatch.setenv("OUTPUT_DIR", str(tmp_path / "from-env"))
    assert main([example_path]) == 0
    assert (tmp_path / "from-env" / "report.json").exists()


def test_all_formats(example_path, tmp_path):
    assert main([example_path, "-o", str(tmp_path), "-f", "md", "html", "yaml"]) == 0
    for name in ("report.json", "report.md", "report.html", "report.yaml"):
        assert (tmp_path / name).exists()
    assert "web-01" in (tmp_path / "report.html").read_text(encoding="utf-8")


def test_missing_file_returns_1_with_clear_message(tmp_path, capsys):
    assert main(["nope.json", "-o", str(tmp_path)]) == 1
    assert "Error: File not found" in capsys.readouterr().err


def test_fail_on_warnings(example_path, tmp_path):
    assert main([example_path, "-o", str(tmp_path), "--fail-on-warnings"]) == 2


def test_stop_untagged_prints_new_cost(example_path, tmp_path, capsys):
    assert main([example_path, "-o", str(tmp_path), "--stop-untagged"]) == 0
    assert "New monthly cost: $123.21 (saved $30.37)" in capsys.readouterr().out
