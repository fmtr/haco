from __future__ import annotations

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import aiomqtt
import pytest

from corio import mqtt

from haco import constants
from haco.client import ClientHaco
from haco.device import Device
from haco.switch import Switch
from haco.utils import RECONNECT_DELAY_SEC


def run(coro):
    return asyncio.run(coro)


class LoopbackClient(ClientHaco):
    """

    ClientHaco with the MQTT broker boundary replaced by in-memory recording.

    """

    def __init__(self, *args, messages=(), **kwargs) -> None:
        self.published: list[tuple[str, object, dict]] = []
        self.subscribed: list[str] = []
        self.enters = 0
        self._messages = list(messages)
        super().__init__(*args, **kwargs)

    @property
    def messages(self):
        async def stream():
            for message in self._messages:
                yield message

        return stream()

    async def subscribe(self, topic, *args, **kwargs) -> None:
        self.subscribed.append(str(topic))

    async def publish(self, topic, payload, **kwargs) -> None:
        self.published.append((str(topic), payload, kwargs))

    async def __aenter__(self):
        self.enters += 1
        return self

    async def __aexit__(self, exc_type, exc, tb) -> bool:
        return False


def build_device(command=None, state=None):
    switch = Switch(name='Main')
    if command is not None:
        switch.command = command
    if state is not None:
        switch.state = state
    return Device(name='Dev', controls=[switch]), switch


def make_client(device, messages=(), **kwargs):
    async def build():
        return LoopbackClient(hostname='broker.invalid', device=device, messages=messages, **kwargs)

    return asyncio.run(build())


def message(topic: str, payload: str) -> SimpleNamespace:
    return SimpleNamespace(topic=SimpleNamespace(value=topic), payload=payload.encode('utf-8'))


def test_default_will_targets_availability_topic() -> None:
    device, _ = build_device()
    client = make_client(device)
    assert client.will.topic == str(constants.TOPIC_AVAIL)
    assert client.will.payload == ClientHaco.OFFLINE
    assert client.will.retain is True
    assert client.will.qos == 1


def test_custom_will_and_identifier_are_used() -> None:
    device, _ = build_device()
    will = mqtt.Will(topic='avail/custom', payload='gone', qos=0, retain=False)

    async def build():
        return ClientHaco(hostname='broker.invalid', device=device, will=will, identifier='fixed-id')

    client = asyncio.run(build())
    assert client.will is will
    assert client.identifier == 'fixed-id'


def test_default_identifier_is_the_machine_client_id() -> None:
    device, _ = build_device()
    client = make_client(device)
    assert client.identifier == constants.CLIENT_ID


def test_client_init_wires_device_parent_and_subscriptions() -> None:
    device, switch = build_device()
    client = make_client(device)
    assert device.parent is client
    assert switch.unique_id == 'dev-main'
    assert set(device.subscriptions) == {f'{client.topic}/dev/main/default/command'}


def test_client_topic_is_the_client_prefix() -> None:
    device, _ = build_device()
    client = make_client(device)
    assert client.topic == constants.TOPIC_CLIENT


def test_handle_subscribes_all_topics_and_dispatches_messages() -> None:
    seen = []

    def state(value):
        seen.append(value)
        return value

    device, switch = build_device(command=lambda value: value, state=state)
    client = make_client(device)
    command_topic = f'{device.topic}/main/default/command'
    client._messages = [message(command_topic, 'ON')]

    run(client.handle())

    assert client.subscribed == list(device.subscriptions)
    assert seen == [True]
    assert (f'{device.topic}/main/default/state', 'ON', {'retain': True}) in client.published


def test_handle_rejects_message_for_unsubscribed_topic() -> None:
    device, _ = build_device(command=lambda value: value, state=lambda value: value)
    client = make_client(device, messages=[message('unlisted/topic', 'ON')])
    with pytest.raises(KeyError):
        run(client.handle())


def test_start_announces_online_and_retries_after_mqtt_error(monkeypatch) -> None:
    sleep = AsyncMock()
    monkeypatch.setattr(asyncio, 'sleep', sleep)

    device, _ = build_device(command=lambda value: value, state=lambda value: value)
    client = make_client(device)
    errors = [aiomqtt.MqttError('drop'), RuntimeError('stop-test')]

    async def flaky_handle():
        raise errors.pop(0)

    client.handle = flaky_handle

    with pytest.raises(RuntimeError, match='stop-test'):
        run(client.start())

    assert client.enters == 2
    sleep.assert_awaited_once_with(RECONNECT_DELAY_SEC)
    assert (client.will.topic, ClientHaco.ONLINE, {'retain': True}) in client.published
