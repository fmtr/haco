from __future__ import annotations

import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from corio import Path

from haco.binary_sensor import BinarySensor, DeviceClass as BSDeviceClass
from haco.button import Button
from haco.climate import Climate
from haco.device import Device
from haco.fan import Fan
from haco.number import Number
from haco.select import Select
from haco.sensor import DeviceClass as SensorDeviceClass
from haco.sensor import Sensor
from haco.switch import Switch
from haco.text import Text
from haco.uom import Uom
from haco.utils import ConvertersBool, ConvertersNumeric, ConvertersString


def announce(control, name='Dev'):
    device = Device(
        name=name,
        controls=[control],
    )
    device.set_parent(SimpleNamespace(
        topic=Path('root/client'),
        will=SimpleNamespace(topic='root/status'),
        publish=AsyncMock(),
    ))
    return control.get_announce()


@pytest.mark.parametrize(
    ('control', 'has_state', 'has_command'),
    [
        (BinarySensor(name='Bs'), True, False),
        (Sensor(name='Sn'), True, False),
        (Button(name='Bt'), False, True),
        (Switch(name='Sw'), True, True),
        (Select(name='Se', options=['x']), True, True),
        (Number(name='Nu'), True, True),
        (Text(name='Tx'), True, True),
        (Fan(name='Fa'), True, True),
    ],
)
def test_capability_shape_per_control(control, has_state: bool, has_command: bool) -> None:
    cap = control.capabilities[0]
    assert (cap.state is not None) is has_state
    assert (cap.command is not None) is has_command


@pytest.mark.parametrize(
    ('control', 'method'),
    [
        (BinarySensor(name='Bs'), 'state'),
        (BinarySensor(name='Bs'), 'command'),
        (Button(name='Bt'), 'command'),
        (Switch(name='Sw'), 'command'),
        (Switch(name='Sw'), 'state'),
        (Select(name='Se', options=['x']), 'command'),
        (Select(name='Se', options=['x']), 'state'),
        (Number(name='Nu'), 'command'),
        (Number(name='Nu'), 'state'),
        (Text(name='Tx'), 'command'),
        (Text(name='Tx'), 'state'),
        (Sensor(name='Sn'), 'command'),
        (Sensor(name='Sn'), 'state'),
        (Fan(name='Fa'), 'command'),
        (Fan(name='Fa'), 'state'),
        (Fan(name='Fa'), 'preset_mode_command'),
        (Fan(name='Fa'), 'preset_mode_state'),
        (Fan(name='Fa'), 'percentage_command'),
        (Fan(name='Fa'), 'percentage_state'),
        (Fan(name='Fa'), 'oscillation_command'),
        (Fan(name='Fa'), 'oscillation_state'),
        (Climate(name='Cl'), 'current_temperature_state'),
        (Climate(name='Cl'), 'temperature_command'),
        (Climate(name='Cl'), 'temperature_state'),
        (Climate(name='Cl'), 'temperature_low_command'),
        (Climate(name='Cl'), 'temperature_low_state'),
        (Climate(name='Cl'), 'temperature_high_command'),
        (Climate(name='Cl'), 'temperature_high_state'),
        (Climate(name='Cl'), 'current_humidity_state'),
        (Climate(name='Cl'), 'target_humidity_command'),
        (Climate(name='Cl'), 'target_humidity_state'),
        (Climate(name='Cl'), 'mode_command'),
        (Climate(name='Cl'), 'mode_state'),
        (Climate(name='Cl'), 'preset_mode_command'),
        (Climate(name='Cl'), 'preset_mode_state'),
        (Climate(name='Cl'), 'fan_mode_command'),
        (Climate(name='Cl'), 'fan_mode_state'),
        (Climate(name='Cl'), 'swing_mode_command'),
        (Climate(name='Cl'), 'swing_mode_state'),
        (Climate(name='Cl'), 'action_state'),
        (Climate(name='Cl'), 'power_command'),
    ],
)
def test_default_control_methods_are_not_implemented(control, method: str) -> None:
    with pytest.raises(NotImplementedError):
        getattr(control, method)(None)


def test_climate_declares_home_assistant_capabilities() -> None:
    names = [cap.name for cap in Climate(name='Cl').get_capabilities()]
    assert names == [
        'current_temperature', 'temperature', 'temperature_low', 'temperature_high',
        'current_humidity', 'target_humidity', 'mode', 'preset_mode', 'fan_mode',
        'swing_mode', 'action', 'power',
    ]


def test_climate_capability_shapes_match_home_assistant_topics() -> None:
    capabilities = Climate(name='Cl').get_capabilities()
    shapes = {cap.name: (cap.state is not None, cap.command is not None) for cap in capabilities}
    assert shapes == {
        'current_temperature': (True, False),
        'temperature': (True, True),
        'temperature_low': (True, True),
        'temperature_high': (True, True),
        'current_humidity': (True, False),
        'target_humidity': (True, True),
        'mode': (True, True),
        'preset_mode': (True, True),
        'fan_mode': (True, True),
        'swing_mode': (True, True),
        'action': (True, False),
        'power': (False, True),
    }


def test_binary_sensor_announce_is_state_only_with_device_class() -> None:
    data = announce(BinarySensor(name='Bs', device_class=BSDeviceClass.MOTION))
    assert data['device_class'] == 'motion'
    assert 'state_topic' in data
    assert 'command_topic' not in data


def test_button_announce_is_command_only() -> None:
    data = announce(Button(name='Bt'))
    assert 'command_topic' in data
    assert 'state_topic' not in data


def test_sensor_announce_carries_unit_and_device_class() -> None:
    data = announce(Sensor(name='Sn', unit_of_measurement=Uom.TEMP_CELSIUS,
                           device_class=SensorDeviceClass.TEMPERATURE))
    assert data['unit_of_measurement'] == '°C'
    assert data['device_class'] == 'temperature'
    assert 'command_topic' not in data


def test_number_announce_carries_range_and_uom() -> None:
    data = announce(Number(name='Nu', min=5, max=50, step=2.5, uom=Uom.PERCENTAGE))
    assert (data['min'], data['max'], data['step']) == (5.0, 50.0, 2.5)
    assert data['mode'] == 'slider'
    assert data['uom'] == '%'


def test_select_announce_carries_options() -> None:
    data = announce(Select(name='Se', options=['alpha', 'beta']))
    assert data['options'] == ['alpha', 'beta']


def test_text_announce_carries_mode_and_limits() -> None:
    data = announce(Text(name='Tx', pattern='^[a-z]+$', min=1, max=8, mode='password'))
    assert data['pattern'] == '^[a-z]+$'
    assert (data['min'], data['max'], data['mode']) == (1, 8, 'password')


def test_fan_announce_carries_speed_range_and_oscillation_payloads() -> None:
    data = announce(Fan(name='Fa', speed_range_min=1, speed_range_max=4,
                        preset_modes=['auto', 'turbo']))
    assert (data['speed_range_min'], data['speed_range_max']) == (1, 4)
    assert data['preset_modes'] == ['auto', 'turbo']
    assert data['payload_oscillation_on'] == 'ON'
    assert data['payload_oscillation_off'] == 'OFF'
    for key in ('preset_mode_state_topic', 'percentage_command_topic', 'oscillation_state_topic'):
        assert key in data


def test_climate_announce_uses_home_assistant_keys() -> None:
    data = announce(Climate(name='Cl', modes=['heat', 'off'], preset_modes=['boost']))
    assert data['min_temp'] == 0.0
    assert data['max_temp'] == 40.0
    assert data['min_humidity'] == 0.0
    assert data['max_humidity'] == 100.0
    assert data['precision'] == 1.0
    assert data['temperature_unit'] == 'C'
    assert data['current_temperature_topic'] == 'root/client/dev/cl/current_temperature/state'
    assert data['current_humidity_topic'] == 'root/client/dev/cl/current_humidity/state'
    assert data['action_topic'] == 'root/client/dev/cl/action/state'
    assert data['power_command_topic'] == 'root/client/dev/cl/power/command'
    assert data['temperature_low_state_topic'] == 'root/client/dev/cl/temperature_low/state'
    assert data['temperature_low_command_topic'] == 'root/client/dev/cl/temperature_low/command'
    assert data['temperature_high_state_topic'] == 'root/client/dev/cl/temperature_high/state'
    assert data['temperature_high_command_topic'] == 'root/client/dev/cl/temperature_high/command'
    for key in ('current_temperature_state_topic', 'current_humidity_state_topic', 'action_state_topic',
                'power_state_topic'):
        assert key not in data


def test_climate_capabilities_use_per_capability_converters() -> None:
    climate = Climate(name='Cl')
    announce(climate)
    caps = {cap.name: cap for cap in climate.capabilities}
    assert caps['current_temperature'].converters is ConvertersNumeric
    assert caps['temperature'].converters is ConvertersNumeric
    assert caps['temperature_low'].converters is ConvertersNumeric
    assert caps['temperature_high'].converters is ConvertersNumeric
    assert caps['current_humidity'].converters is ConvertersNumeric
    assert caps['target_humidity'].converters is ConvertersNumeric
    for name in ('mode', 'preset_mode', 'fan_mode', 'swing_mode', 'action'):
        assert caps[name].converters is ConvertersString
    assert caps['power'].converters is ConvertersBool


def test_announce_payloads_are_json_serializable() -> None:
    data = announce(Sensor(name='Sn', unit_of_measurement=Uom.SPEED_MILES_PER_HOUR,
                           device_class=SensorDeviceClass.SPEED))
    assert json.loads(json.dumps(data))['unit_of_measurement'] == 'mph'


def test_uom_values_are_unique_strings() -> None:
    values = [uom.value for uom in Uom]
    assert all(isinstance(value, str) and value for value in values)
    assert len(values) == len(set(values))
