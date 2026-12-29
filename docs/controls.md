---
weight: -10
---

`haco` provides several control types that correspond to Home Assistant platforms. Each control typically has a
`state` and a `command` method that you can override to handle communication.

!!! note "Import from the Platform Module"

    Controls are imported from their platform module, e.g. `from haco.button import Button`. They are not exported
    from the top-level `haco` package.

# Supported Controls

## Button

A button in Home Assistant that can be pressed to trigger an action in your script.

- **Platform**: `button`
- **Overridable Methods**:
    - `command(self, value: None)`: Called when the button is pressed in Home Assistant.

```python
from haco.button import Button

class MyButton(Button):
    def command(self, value: None):
        print("Button was pressed!")
```

## Binary Sensor

A read-only sensor that reports an on/off (boolean) state, optionally with a Home Assistant device class such as
`motion`, `door`, or `smoke`.

- **Platform**: `binary_sensor`
- **Parameters**: `device_class` (a `haco.binary_sensor.DeviceClass` member, optional)
- **Overridable Methods**:
    - `state(self, value: bool | None) -> bool`: Should return the current state (`True` for on, `False` for off).
    - `command` is not supported; binary sensors are read-only.

```python
from haco.binary_sensor import BinarySensor, DeviceClass

class MyDoorSensor(BinarySensor):
    device_class = DeviceClass.DOOR

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._open = False

    def state(self, value: bool | None) -> bool:
        return self._open
```

## Switch

A toggle switch that can be turned on or off.

- **Platform**: `switch`
- **Overridable Methods**:
    - `state(self, value: bool | None) -> bool`: Should return the current state of the switch (`True` for on, `False` for off).
    - `command(self, value: bool) -> bool`: Called when the switch is toggled in Home Assistant.

```python
from haco.switch import Switch

class MySwitch(Switch):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._on = False

    def state(self, value: bool | None) -> bool:
        return self._on

    def command(self, value: bool) -> bool:
        self._on = value
        print(f"Switch is now {'ON' if self._on else 'OFF'}")
```

## Sensor

A read-only sensor that displays a value in Home Assistant.

- **Platform**: `sensor`
- **Overridable Methods**:
    - `state(self, value)`: Should return the current value of the sensor.

```python
from haco.sensor import Sensor

class MySensor(Sensor):
    def state(self, value):
        return 42  # Or some dynamic value
```

## Number

A slider or input box for numeric values.

- **Platform**: `number`
- **Parameters**: `min`, `max`, `step`, `mode` (`slider` or `box`), `uom` (optional unit of measurement)
- **Overridable Methods**:
    - `state(self, value: float | None) -> float`: Should return the current numeric value.
    - `command(self, value: float) -> float`: Called when the value is changed in Home Assistant.

## Select

A dropdown list of options.

- **Platform**: `select`
- **Parameters**: `options` (list of strings)
- **Overridable Methods**:
    - `state(self, value: str | None) -> str`: Should return the currently selected option.
    - `command(self, value: str) -> str`: Called when a new option is selected in Home Assistant.

## Fan

A fan with on/off control plus optional speed percentage, preset modes, and oscillation.

- **Platform**: `fan`
- **Parameters**: `speed_range_min`, `speed_range_max`, `preset_modes` (list of strings)
- **Overridable Methods**:
    - `command(self, value: bool) -> bool` / `state(self, value: bool | None) -> bool`: On/off state.
    - `preset_mode_command(self, value: str) -> str` / `preset_mode_state(self, value: str | None) -> str`: Preset mode.
    - `percentage_command(self, value: int) -> int` / `percentage_state(self, value: int | None) -> int`: Speed percentage.
    - `oscillation_command(self, value: bool) -> bool` / `oscillation_state(self, value: bool | None) -> bool`: Oscillation.

## Climate

A HVAC control with target and measured temperature, target and measured humidity, and mode selection.

- **Platform**: `climate`
- **Parameters**: `temperature_unit` (`C` or `F`), `min_temp`, `max_temp`, `min_humidity`, `max_humidity`,
  `precision` (`0.1`, `0.5` or `1.0`), `modes`, `preset_modes`, `fan_modes`, `swing_modes` (lists of strings)
- **Overridable Methods**:
    - `temperature_command(self, value: float) -> float` / `temperature_state(self, value: float | None) -> float`:
      Target temperature.
    - `temperature_low_command(self, value: float) -> float` / `temperature_low_state(self, value: float | None) -> float`:
      Lower target temperature, used when Home Assistant shows separate heating and cooling setpoints.
    - `temperature_high_command(self, value: float) -> float` / `temperature_high_state(self, value: float | None) -> float`:
      Upper target temperature.
    - `current_temperature_state(self, value: float | None) -> float`: Measured temperature, read-only.
    - `target_humidity_command(self, value: float) -> float` / `target_humidity_state(self, value: float | None) -> float`:
      Target humidity.
    - `current_humidity_state(self, value: float | None) -> float`: Measured humidity, read-only.
    - `mode_command(self, value: str) -> str` / `mode_state(self, value: str | None) -> str`: HVAC mode.
    - `preset_mode_command(self, value: str) -> str` / `preset_mode_state(self, value: str | None) -> str`: Preset mode.
    - `fan_mode_command(self, value: str) -> str` / `fan_mode_state(self, value: str | None) -> str`: Fan mode.
    - `swing_mode_command(self, value: str) -> str` / `swing_mode_state(self, value: str | None) -> str`: Swing mode.
    - `action_state(self, value: str | None) -> str`: Current HVAC action, read-only.
    - `power_command(self, value: bool) -> bool`: Power toggle, command only.

!!! note "Topic Keys Match Home Assistant"

    Each capability publishes the discovery key Home Assistant expects: `current_temperature_topic` and
    `current_humidity_topic` carry measured values, `action_topic` carries the current HVAC action, the dual
    setpoints use `temperature_low_*_topic` and `temperature_high_*_topic`, and `power_command_topic` has no
    state counterpart. Read-only capabilities publish state but never subscribe to a command topic.

```python
from haco.climate import Climate


class MyClimate(Climate):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._target = 21.0
        self._mode = "heat"

    def temperature_command(self, value: float) -> float:
        self._target = value
        return self._target

    def temperature_state(self, value: float | None) -> float:
        return self._target

    def current_temperature_state(self, value: float | None) -> float:
        return 19.5


climate = MyClimate(name="Living Room", modes=["heat", "off"], precision=0.5)
```

## Text

A text input field in Home Assistant.

- **Platform**: `text`
- **Parameters**: `pattern` (optional regex validation), `min` and `max` (length bounds), `mode` (`text` or `password`)
- **Overridable Methods**:
    - `state(self, value: str | None) -> str`: Should return the current text.
    - `command(self, value: str) -> str`: Called when new text is entered in Home Assistant.

# Customizing Controls

Most controls accept common parameters in their constructor:

- `name`: The display name in Home Assistant.
- `icon`: An optional MDI icon (e.g., `mdi:lightbulb` or just `lightbulb`).

Example:

```python
btn = Button(name="Panic Button", icon="alert")
```

# Advanced: Custom Capabilities

For more complex platforms like `climate`,
`haco` uses "Capabilities". A capability groups a state and a command topic. You can see how these are implemented in
`haco/climate.py`.
