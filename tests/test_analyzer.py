from cloud_inventory.analyzer import build_report, estimate_cost


def test_expected_result_for_example_data(servers):
    report = build_report(servers)
    assert report["total_servers"] == 10
    assert report["by_state"] == {"running": 7, "stopped": 3}
    assert report["by_region"] == {"us-east-1": 4, "eu-west-1": 3, "us-west-2": 3}
    assert report["monthly_cost"] == 153.58


def test_warnings(servers):
    warnings = build_report(servers)["warnings"]
    assert {"type": "missing_env_tag", "server": "test-01"} in warnings
    assert any(w["type"] == "unknown_type" and w["server"] == "legacy-01" for w in warnings)
    assert len(warnings) == 2


def test_unknown_type_is_skipped_not_crashing(servers):
    total, unknown = estimate_cost(servers)
    assert total == 153.58
    assert [s.name for s in unknown] == ["legacy-01"]


def test_cost_breakdowns_add_up_to_total(servers):
    report = build_report(servers)
    assert round(sum(report["cost_by_env"].values()), 2) == report["monthly_cost"]
    assert round(sum(report["cost_by_region"].values()), 2) == report["monthly_cost"]
    assert report["cost_by_env"]["untagged"] == 30.37


def test_savings_section(servers):
    savings = build_report(servers)["savings"]
    assert savings["stopped_servers"] == ["dev-01", "dev-02", "batch-01"]
    assert savings["most_expensive_running"] == {"name": "db-01", "monthly_cost": 70.08}


def test_stop_untagged_simulation(servers):
    report = build_report(servers, stop_untagged=True)
    result = report["stop_untagged"]
    assert result["stopped"] == ["test-01"]
    assert result["new_monthly_cost"] == 123.21
    assert result["saved"] == 30.37
    assert report["monthly_cost"] == 153.58  # the main numbers show the real state
