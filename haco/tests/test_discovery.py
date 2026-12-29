from __future__ import annotations

import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from corio import Path

from haco.button import Button
from haco.device import Device
from haco.switch import Switch


def run(coro):
    return asyncio.run(coro)


@pytest.fixture
def publisher():
    return SimpleNamespace(
        topic=Path('root/client'),
        will=SimpleNamespace(topic='root/status'),
        publish=AsyncMock(),
    )


def build(*controls, name='My Dev!', **device_kwargs):
    device = Device(name=name, controls=list(controls), **device_kwargs)
    return device


def test_set_parent_sanitizes_identifiers_and_merges_subscriptions(publisher) -> None:
    switch = Switch(name='Main')
    button = Button(name='Go')
    device = build(switch, button, name='My Dev!')
    device.set_parent(publisher)

    assert device.identifiers == ['my-dev']
    assert device.name_san == 'my-dev'
    subs = device.subscriptions
    assert f'{publisher.topic}/my-dev/main/default/command' in subs
    assert f'{publisher.topic}/my-dev/go/default/command' in subs
    assert switch.subscriptions is not None and button.subscriptions is not None


def test_device_topic_is_client_prefix_plus_sanitized_name(publisher) -> None:
    device = build(Switch(name='Main'), name='My Dev!')
    device.set_parent(publisher)
    assert device.topic == Path('root/client/my-dev')
    assert device.topic is device.topic


def test_device_announce_publishes_discovery_config_per_control(publisher) -> None:
    switch = Switch(name='Main')
    button = Button(name='Go')
    device = build(switch, button, name='Dev')
    device.set_parent(publisher)

    run(device.announce())

    topics = [call.args[0] for call in publisher.publish.await_args_list]
    assert topics == [
        'homeassistant/switch/dev-main/config',
        'homeassistant/button/dev-go/config',
    ]
    payload = json.loads(publisher.publish.await_args_list[0].args[1])
    assert payload['platform'] == 'switch'
    assert payload['unique_id'] == 'dev-main'
    assert payload['availability_topic'] == 'root/status'
    assert all(call.kwargs == {'retain': True} for call in publisher.publish.await_args_list)


def test_device_initialise_announces_then_publishes_initial_state(publisher) -> None:
    def state(value):
        return True

    switch = Switch(name='Main')
    switch.state = state
    button = Button(name='Go')
    button.command = lambda value: value
    device = build(switch, button, name='Dev')
    device.set_parent(publisher)

    run(device.initialise())

    topics = [call.args[0] for call in publisher.publish.await_args_list]
    assert topics == [
        'homeassistant/switch/dev-main/config',
        'root/client/dev/main/default/state',
        'homeassistant/button/dev-go/config',
    ]
    state_call = publisher.publish.await_args_list[1]
    assert state_call.args == ('root/client/dev/main/default/state', 'ON')


def test_control_parent_property_returns_device(publisher) -> None:
    switch = Switch(name='Main')
    device = build(switch, name='Dev')
    device.set_parent(publisher)
    assert switch.parent is device


def test_announce_topic_uses_platform_and_unique_id(publisher) -> None:
    switch = Switch(name='Main')
    device = build(switch, name='Dev')
    device.set_parent(publisher)
    assert switch.announce_topic == 'homeassistant/switch/dev-main/config'


def test_initial_state_survives_unimplemented_state_method(publisher) -> None:
    switch = Switch(name='Main')
    device = build(switch, name='Dev')
    device.set_parent(publisher)

    run(device.initialise())

    topics = [call.args[0] for call in publisher.publish.await_args_list]
    assert topics == ['homeassistant/switch/dev-main/config']


def test_model_dump_accepts_iterable_exclude(publisher) -> None:
    switch = Switch(name='Main')
    switch.runtime_note = 'transient'
    data = switch.model_dump(exclude=['name'])
    assert 'name' not in data
    assert 'runtime_note' not in data
    assert data['platform'] == 'switch'


def test_icon_prefixing_is_applied_once() -> None:
    assert Switch(name='A', icon='power').icon == 'mdi:power'
    assert Switch(name='B', icon='mdi:fire').icon == 'mdi:fire'
    assert Switch(name='C').icon is None
