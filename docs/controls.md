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
