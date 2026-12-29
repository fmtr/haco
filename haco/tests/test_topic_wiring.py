from __future__ import annotations

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from corio import Path

from haco.button import Button
from haco.climate import Climate
from haco.device import Device
from haco.fan import Fan
from haco.switch import Switch
from haco.topics import AnnounceTopic, AnnounceTopicState
from haco.utils import ConvertersBool, ConvertersNumeric, ConvertersString


def run(coro):
    return asyncio.run(coro)


def message(payload: str) -> SimpleNamespace:
    return SimpleNamespace(payload=payload.encode('utf-8'))


@pytest.fixture
def publisher():
    return SimpleNamespace(
        topic=Path('root/client'),
        will=SimpleNamespace(topic='root/status'),
        publish=AsyncMock(),
    )


def wire(control, name='Dev'):
    device = Device(name=name, controls=[control])
    device.set_parent(SimpleNamespace(
        topic=Path('root/client'),
        will=SimpleNamespace(topic='root/status'),
        publish=AsyncMock(),
    ))
    return device


def test_base_topic_has_no_subscriptions() -> None:
    assert AnnounceTopic().get_subscriptions() == {}


def test_base_topic_handle_is_not_implemented() -> None:
    with pytest.raises(NotImplementedError):
        run(AnnounceTopic().handle('anything'))


def test_state_topic_is_output_only() -> None:
    assert AnnounceTopicState().get_subscriptions() == {}


def test_default_capability_uses_bare_io_keys_and_paths() -> None:
    switch = Switch(name='Main')
    wire(switch)
    cap = switch.capabilities[0]
    assert cap.state.topic_key == 'state_topic'
    assert cap.command.topic_key == 'command_topic'
    assert cap.state.topic == 'root/client/dev/main/default/state'
    assert cap.command.topic == 'root/client/dev/main/default/command'
    assert cap.command.get_subscriptions() == {cap.command.topic: cap.command}


def test_named_capability_fills_capability_in_key_and_path() -> None:
    climate = Climate(name='Cl')
    wire(climate, name='Dev')
    temperature = next(cap for cap in climate.capabilities if cap.name == 'temperature')
    assert temperature.state.topic_key == 'temperature_state_topic'
    assert temperature.command.topic_key == 'temperature_command_topic'
    assert temperature.state.topic == 'root/client/dev/cl/temperature/state'
    assert temperature.state.callback_name == 'temperature_state'
    assert temperature.state.callback_class_method_name == 'Climate.temperature_state'


def test_stateless_capability_announces_state_key_only() -> None:
    climate = Climate(name='Cl')
    wire(climate)
    current = next(cap for cap in climate.capabilities if cap.name == 'current_temperature')
    assert current.command is None
    assert current.topics == [current.state]
    assert current.get_announce() == {'current_temperature_topic': current.state.topic}


def test_command_only_capability_announces_command_key_only() -> None:
    climate = Climate(name='Cl')
    wire(climate)
    power = next(cap for cap in climate.capabilities if cap.name == 'power')
    assert power.state is None
    assert power.topics == [power.command]
    assert power.get_announce() == {'power_command_topic': power.command.topic}
    assert power.command.get_subscriptions() == {power.command.topic: power.command}


def test_set_parent_replaces_control_methods_and_keeps_originals() -> None:
    switch = Switch(name='Main')
    wire(switch)
    command_topic = switch.capabilities[0].command
    assert switch.command.__self__ is command_topic
    assert command_topic.control_method.__self__ is switch


def test_command_without_state_capability_publishes_nothing(publisher) -> None:
    seen = []
    button = Button(name='Go')
    button.command = lambda value: seen.append(value)
    device = Device(name='Dev', controls=[button])
    device.set_parent(publisher)

    run(button.capabilities[0].command.handle(message('ON')))

    assert seen == [True]
    publisher.publish.assert_not_awaited()


def test_unimplemented_state_method_stops_without_publish(publisher) -> None:
    switch = Switch(name='Main')
    device = Device(name='Dev', controls=[switch])
    device.set_parent(publisher)

    result = run(switch.capabilities[0].state.handle(True))

    assert result is None
    publisher.publish.assert_not_awaited()


def test_fan_capabilities_use_per_capability_converters() -> None:
    fan = Fan(name='Fn')
    wire(fan)
    caps = {cap.name or 'default': cap for cap in fan.capabilities}
    assert caps['default'].converters is ConvertersBool
    assert caps['preset_mode'].converters is ConvertersString
    assert caps['percentage'].converters is ConvertersNumeric
    assert caps['oscillation'].converters is ConvertersBool


def test_fan_named_command_dispatch_converts_and_republishes() -> None:
    seen = []
    fan = Fan(name='Fn')
    fan.percentage_command = lambda value: seen.append(value) or value
    fan.percentage_state = lambda value: value
    wire(fan)
    percentage = next(cap for cap in fan.capabilities if cap.name == 'percentage')

    run(percentage.command.handle(message('42')))

    assert seen == [42]
    device = fan.device
    device.client.publish.assert_awaited_once_with(
        'root/client/dev/fn/percentage/state', '42', retain=True
    )


def test_climate_numeric_command_round_trips_through_mqtt_boundary() -> None:
    seen = []
    climate = Climate(name='Cl')
    climate.temperature_command = lambda value: seen.append(value) or value
    climate.temperature_state = lambda value: value
    wire(climate)
    temperature = next(cap for cap in climate.capabilities if cap.name == 'temperature')

    run(temperature.command.handle(message('21.5')))

    assert seen == [21.5]
    climate.device.client.publish.assert_awaited_once_with(
        'root/client/dev/cl/temperature/state', '21.5', retain=True
    )


def test_climate_mode_command_round_trips_through_mqtt_boundary() -> None:
    seen = []
    climate = Climate(name='Cl')
    climate.mode_command = lambda value: seen.append(value) or value
    climate.mode_state = lambda value: value
    wire(climate)
    mode = next(cap for cap in climate.capabilities if cap.name == 'mode')

    run(mode.command.handle(message('heat')))

    assert seen == ['heat']
    climate.device.client.publish.assert_awaited_once_with(
        'root/client/dev/cl/mode/state', 'heat', retain=True
    )


def test_climate_command_only_power_publishes_nothing() -> None:
    seen = []
    climate = Climate(name='Cl')
    climate.power_command = lambda value: seen.append(value) or value
    wire(climate)
    power = next(cap for cap in climate.capabilities if cap.name == 'power')

    run(power.command.handle(message('ON')))

    assert seen == [True]
    climate.device.client.publish.assert_not_awaited()


def test_climate_measured_state_publishes_numeric_payload() -> None:
    climate = Climate(name='Cl')
    climate.current_temperature_state = lambda value: 18.25
    wire(climate)
    current = next(cap for cap in climate.capabilities if cap.name == 'current_temperature')

    result = run(current.state.handle(None))

    assert result == '18.25'
    climate.device.client.publish.assert_awaited_once_with(
        'root/client/dev/cl/current_temperature/state', '18.25', retain=True
    )


@pytest.mark.parametrize('setpoint', ['temperature_low', 'temperature_high'])
def test_climate_dual_setpoint_command_round_trips_through_mqtt_boundary(setpoint: str) -> None:
    seen = []
    climate = Climate(name='Cl')
    setattr(climate, f'{setpoint}_command', lambda value: seen.append(value) or value)
    setattr(climate, f'{setpoint}_state', lambda value: value)
    device = wire(climate)
    capability = next(cap for cap in climate.capabilities if cap.name == setpoint)

    run(capability.command.handle(message('18.5')))

    assert seen == [18.5]
    assert capability.command.topic in device.subscriptions
    climate.device.client.publish.assert_awaited_once_with(
        f'root/client/dev/cl/{setpoint}/state', '18.5', retain=True
    )


def test_climate_action_state_is_read_only_and_publishes_text() -> None:
    climate = Climate(name='Cl')
    climate.action_state = lambda value: 'heating'
    device = wire(climate)
    action = next(cap for cap in climate.capabilities if cap.name == 'action')

    result = run(action.state.handle(None))

    assert result == 'heating'
    assert action.command is None
    assert action.state.topic not in device.subscriptions
    climate.device.client.publish.assert_awaited_once_with(
        'root/client/dev/cl/action/state', 'heating', retain=True
    )


def test_climate_declares_every_wired_control_method() -> None:
    climate = Climate(name='Cl')
    wire(climate)
    for cap in climate.capabilities:
        for topic in cap.topics:
            assert topic.control_method is not None, topic.callback_class_method_name


def test_fan_oscillation_round_trips_bool_payloads() -> None:
    fan = Fan(name='Fn')
    fan.oscillation_command = lambda value: value
    fan.oscillation_state = lambda value: value
    wire(fan)
    oscillation = next(cap for cap in fan.capabilities if cap.name == 'oscillation')

    run(oscillation.command.handle(message('OFF')))

    fan.device.client.publish.assert_awaited_once_with(
        'root/client/dev/fn/oscillation/state', 'OFF', retain=True
    )
