from __future__ import annotations

from types import SimpleNamespace

import pytest

from corio import Path

from haco.climate import Climate
from haco.device import Device
from haco.switch import Switch


@pytest.fixture
def client_stub():
    return SimpleNamespace(
        topic=Path("root/client"),
        will=SimpleNamespace(topic="root/status"),
    )


def test_switch_announce_payload_matches_expected(client_stub):
    switch = Switch(name="Main", icon="power")
    device = Device(name="Dev", controls=[switch])
    device.set_parent(client_stub)

    data = switch.get_announce()
    assert data == {
        "platform": "switch",
        "name": "Main",
        "icon": "mdi:power",
        "unique_id": "dev-main",
        "availability_topic": "root/status",
        "device": {
            "name": "Dev",
            "identifiers": ["dev"],
        },
        "state_topic": "root/client/dev/main/default/state",
        "command_topic": "root/client/dev/main/default/command",
    }


def test_climate_announce_payload_has_expected_ha_keys(client_stub):
    climate = Climate(name="Cl")
    device = Device(name="Dev", controls=[climate])
    device.set_parent(client_stub)

    data = climate.get_announce()

    expected_subset = {
        "platform",
        "name",
        "unique_id",
        "availability_topic",
        "temperature_unit",
        "min_temp",
        "max_temp",
        "min_humidity",
        "max_humidity",
        "precision",
        "current_temperature_topic",
        "current_humidity_topic",
        "temperature_command_topic",
        "temperature_state_topic",
        "temperature_low_command_topic",
        "temperature_low_state_topic",
        "temperature_high_command_topic",
        "temperature_high_state_topic",
        "target_humidity_command_topic",
        "target_humidity_state_topic",
        "mode_command_topic",
        "mode_state_topic",
        "preset_mode_command_topic",
        "fan_mode_command_topic",
        "swing_mode_command_topic",
        "power_command_topic",
        "action_topic",
    }
    assert expected_subset.issubset(set(data))
    for key in ("power_state_topic", "current_temperature_state_topic", "temperature_min",
                "action_state_topic", "current_humidity_state_topic"):
        assert key not in data
    assert not any(key in data for key in {"capabilities", "subscriptions", "parent"})
    assert not any(callable(value) for value in data.values())


def test_control_announce_includes_device_announce_data(client_stub):
    switch = Switch(name="Main")
    device = Device(
        name="Dev",
        manufacturer="ACME",
        model="Model X",
        sw_version="1.2.3",
        controls=[switch],
    )
    device.set_parent(client_stub)

    data = switch.get_announce()
    assert data["device"] == {
        "name": "Dev",
        "manufacturer": "ACME",
        "model": "Model X",
        "sw_version": "1.2.3",
        "identifiers": ["dev"],
    }
    assert "controls" not in data["device"]
    assert "parent" not in data["device"]
    assert "subscriptions" not in data["device"]


def test_model_dump_excludes_runtime_extra_attributes():
    switch = Switch(name="Main")
    switch.dynamic_callback = lambda value: value

    dumped = switch.model_dump()
    assert "dynamic_callback" not in dumped


def test_parent_wiring_sets_control_subscriptions(client_stub):
    switch = Switch(name="Main")
    device = Device(name="Dev", controls=[switch])
    device.set_parent(client_stub)

    assert switch.unique_id == "dev-main"
    assert switch.availability_topic == "root/status"
    assert device.subscriptions is not None
    assert "root/client/dev/main/default/command" in device.subscriptions
    handler = device.subscriptions["root/client/dev/main/default/command"]
    assert hasattr(handler, "handle")
