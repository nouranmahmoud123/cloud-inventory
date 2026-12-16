import pytest

from cloud_inventory.errors import InventoryError
from cloud_inventory.loader import load_servers_from_aws, load_servers_from_json


def test_loads_all_servers(servers):
    assert len(servers) == 10
    assert servers[0].name == "web-01"


def test_missing_file_gives_clear_error():
    with pytest.raises(InventoryError, match="File not found"):
        load_servers_from_json("does-not-exist.json")


def test_invalid_json_gives_clear_error(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    with pytest.raises(InventoryError, match="not valid JSON"):
        load_servers_from_json(str(bad))


def test_wrong_structure_gives_clear_error(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text('{"servers": [{"name": "only-a-name"}]}', encoding="utf-8")
    with pytest.raises(InventoryError, match="Unexpected structure"):
        load_servers_from_json(str(bad))


def test_aws_source_reads_ec2_instances(monkeypatch):
    moto = pytest.importorskip("moto")
    boto3 = pytest.importorskip("boto3")
    for key in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY"):
        monkeypatch.setenv(key, "testing")

    with moto.mock_aws():
        ec2 = boto3.client("ec2", region_name="us-east-1")
        ec2.run_instances(
            ImageId="ami-12345678",
            MinCount=1,
            MaxCount=1,
            InstanceType="t3.small",
            TagSpecifications=[
                {
                    "ResourceType": "instance",
                    "Tags": [{"Key": "Name", "Value": "aws-web"}, {"Key": "env", "Value": "prod"}],
                }
            ],
        )
        servers = load_servers_from_aws("us-east-1")

    assert len(servers) == 1
    assert servers[0].name == "aws-web"
    assert servers[0].instance_type == "t3.small"
    assert servers[0].state == "running"
    assert servers[0].env == "prod"
