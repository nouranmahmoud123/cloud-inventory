import pytest

from cloud_inventory.errors import UnknownInstanceType
from cloud_inventory.models import Server


def make(instance_type="t3.small", state="running", tags=None):
    return Server("srv", instance_type, "us-east-1", state, tags or {})


def test_running_server_cost():
    # 0.0208 per hour x 730 hours = 15.184 -> 15.18
    assert make("t3.small", "running").monthly_cost() == 15.18


def test_stopped_server_costs_zero():
    assert make("m5.large", "stopped").monthly_cost() == 0


def test_unknown_type_raises():
    with pytest.raises(UnknownInstanceType):
        make("t2.nano", "running").monthly_cost()


def test_stopped_server_with_unknown_type_does_not_raise():
    assert make("t2.nano", "stopped").monthly_cost() == 0


def test_has_env_tag():
    assert make(tags={"env": "prod"}).has_env_tag()
    assert not make(tags={"owner": "x"}).has_env_tag()
    assert not make(tags={"env": ""}).has_env_tag()


def test_stop_changes_state_and_cost():
    server = make("t3.small", "running")
    server.stop()
    assert server.state == "stopped"
    assert server.monthly_cost() == 0


def test_from_dict_requires_name():
    with pytest.raises(KeyError):
        Server.from_dict({"type": "t3.small", "region": "r", "state": "running"})
