from __future__ import annotations

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from corio import Path

from haco.examples.proscenic_t21 import NullTransport, T21, Transport, get_device


def run(coro):
    return asyncio.run(coro)


def message(payload: str) -> SimpleNamespace:
    return SimpleNamespace(payload=payload.encode('utf-8'))


class RecordingTransport(Transport):
    def __init__(self) -> None:
        self.commands: list[str] = []

    async def send(self, command: str) -> None:
        self.commands.append(command)


@pytest.fixture
def transport():
    return RecordingTransport()


@pytest.fixture
def device(transport):
    device = get_device(transport=transport)
    device.set_parent(SimpleNamespace(
        topic=Path('root/client'),
        will=SimpleNamespace(topic='root/status'),
        publish=AsyncMock(),
    ))
    return device


def control(device: T21, name: str):
    return next(c for c in device.controls if c.name == name)


def published(device: T21) -> list[tuple]:
    return [(*call.args, call.kwargs['retain']) for call in device.client.publish.await_args_list]


def tuya_received(*dps: tuple[int, int, str]) -> dict:
    # Shape of the TuyaReceived object Tasmota publishes (xdrv_16_tuyamcu_v2).
    frame = '55AA0307000D0104000102020200040000001A40'
    data = {'Data': frame, 'Cmnd': 7, 'CmndData': frame[12:-2]}
    for dp_id, dp_type, raw in dps:
        data[f'DpType{dp_type}Id{dp_id}'] = int(raw, 16)
        data[str(dp_id)] = {'DpId': dp_id, 'DpIdType': dp_type, 'DpIdData': raw}

    return data


def test_default_transport_is_offline() -> None:
    device = get_device()
    assert isinstance(device.transport, NullTransport)
    run(device.query())


def test_query_sends_tuya_send0(transport) -> None:
    run(get_device(transport=transport).query())
    assert transport.commands == ['TuyaSend0']


def test_power_command_round_trip(device, transport) -> None:
    power = control(device, 'Power')

    run(power.capabilities[0].command.handle(message('ON')))

    assert transport.commands == ['TuyaSend1 1,1']
    device.client.publish.assert_awaited_once_with(
        'root/client/proscenic-t21/power/default/state', 'ON', retain=True,
    )


def test_cookbook_command_maps_option_index(device, transport) -> None:
    cookbook = control(device, 'Cookbook')

    run(cookbook.capabilities[0].command.handle(message('Pizza')))

    assert transport.commands == ['TuyaSend4 3,3']
    device.client.publish.assert_awaited_once_with(
        'root/client/proscenic-t21/cookbook/default/state', 'Pizza', retain=True,
    )


def test_cooking_time_command(device, transport) -> None:
    cooking_time = control(device, 'Cooking Time')

    run(cooking_time.capabilities[0].command.handle(message('20')))

    assert transport.commands == ['TuyaSend2 7,20']
    device.client.publish.assert_awaited_once_with(
        'root/client/proscenic-t21/cooking-time/default/state', '20', retain=True,
    )


def test_celsius_command_converts_to_fahrenheit_datapoint(device, transport) -> None:
    temp_c = control(device, 'Cooking Temperature (C)')

    run(temp_c.capabilities[0].command.handle(message('180')))

    assert transport.commands == ['TuyaSend2 103,356']
    device.client.publish.assert_awaited_once_with(
        'root/client/proscenic-t21/cooking-temperature-c/default/state', '180', retain=True,
    )


def test_status_datapoint_updates_sensor_state(device) -> None:
    run(device.handle_status(tuya_received((5, 4, "02"))))

    assert published(device) == [('root/client/proscenic-t21/status/default/state', 'Cooking', True)]


def test_power_status_datapoint_publishes_bool_state(device) -> None:
    run(device.handle_status(tuya_received((1, 1, "01"))))

    assert published(device) == [('root/client/proscenic-t21/power/default/state', 'ON', True)]


def test_temperature_datapoint_updates_both_scales(device) -> None:
    run(device.handle_status(tuya_received((103, 2, "00000164"))))

    assert published(device) == [
        ('root/client/proscenic-t21/cooking-temperature-f/default/state', '356', True),
        ('root/client/proscenic-t21/cooking-temperature-c/default/state', '180', True),
    ]


def test_time_remaining_status_datapoint(device) -> None:
    run(device.handle_status(tuya_received((8, 2, "0000000F"))))

    assert published(device) == [('root/client/proscenic-t21/time-remaining/default/state', '15', True)]


def test_unknown_datapoint_is_ignored(device) -> None:
    run(device.handle_status(tuya_received((99, 2, "00000001"))))

    device.client.publish.assert_not_awaited()


def test_full_tuya_received_payload(device) -> None:
    payload = tuya_received((1, 1, '01'), (7, 2, '0000000F'))

    assert payload['Data'] == '55AA0307000D0104000102020200040000001A40'
    assert payload['Cmnd'] == 7
    assert payload['DpType1Id1'] == 1
    assert payload['7'] == {'DpId': 7, 'DpIdType': 2, 'DpIdData': '0000000F'}

    run(device.handle_status(payload))

    assert published(device) == [
        ('root/client/proscenic-t21/power/default/state', 'ON', True),
        ('root/client/proscenic-t21/cooking-time/default/state', '15', True),
    ]


@pytest.mark.parametrize(('name', 'payload', 'command', 'topic', 'state'), [
    ('Cook/Pause', 'ON', 'TuyaSend1 2,1', 'cook-pause', 'ON'),
    ('Delay Time', '30', 'TuyaSend2 6,30', 'delay-time', '30'),
    ('Keep Warm Time', '45', 'TuyaSend2 105,45', 'keep-warm-time', '45'),
    ('Cooking Temperature (F)', '350', 'TuyaSend2 103,350', 'cooking-temperature-f', '350'),
])
def test_remaining_command_round_trips(device, transport, name, payload, command, topic, state) -> None:
    control_ = control(device, name)

    run(control_.capabilities[0].command.handle(message(payload)))

    assert transport.commands == [command]
    device.client.publish.assert_awaited_once_with(
        f'root/client/proscenic-t21/{topic}/default/state', state, retain=True,
    )


@pytest.mark.parametrize(('dp_id', 'dp_type', 'raw', 'topic', 'state'), [
    (2, 1, '01', 'cook-pause', 'ON'),
    (3, 4, '05', 'cookbook', 'Fish'),
    (6, 2, '0000000A', 'delay-time', '10'),
    (105, 2, '0000000A', 'keep-warm-time', '10'),
])
def test_remaining_status_datapoints(device, dp_id, dp_type, raw, topic, state) -> None:
    run(device.handle_status(tuya_received((dp_id, dp_type, raw))))

    assert published(device) == [(f'root/client/proscenic-t21/{topic}/default/state', state, True)]
