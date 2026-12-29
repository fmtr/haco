from typing import ClassVar, Literal

from haco.capabilities import Capability
from haco.control import Control
from haco.topics import AnnounceTopicState
from haco.utils import ConvertersNumeric, ConvertersString


class Climate(Control):
    """

    A climate control for managing HVAC systems.

    """
    DATA: ClassVar[dict] = dict(
        platform='climate'
    )


    temperature_unit: Literal["C", "F"] = "C"
    min_temp: float = 0
    max_temp: float = 40
    min_humidity: float = 0
    max_humidity: float = 100
    precision: float = 1.0
    modes: list[str] | None = None
    preset_modes: list[str] | None = None
    fan_modes: list[str] | None = None
    swing_modes: list[str] | None = None

    def current_temperature_state(self, value: float | None) -> float:
        """

        Return the measured temperature.

        """
        raise NotImplementedError()

    def temperature_command(self, value: float) -> float:
        """

        Handle target temperature commands.

        """
        raise NotImplementedError()

    def temperature_state(self, value: float | None) -> float:
        """

        Return the current target temperature.

        """
        raise NotImplementedError()

    def temperature_low_command(self, value: float) -> float:
        """

        Handle lower target temperature commands.

        """
        raise NotImplementedError()

    def temperature_low_state(self, value: float | None) -> float:
        """

        Return the current lower target temperature.

        """
        raise NotImplementedError()

    def temperature_high_command(self, value: float) -> float:
        """

        Handle upper target temperature commands.

        """
        raise NotImplementedError()

    def temperature_high_state(self, value: float | None) -> float:
        """

        Return the current upper target temperature.

        """
        raise NotImplementedError()

    def current_humidity_state(self, value: float | None) -> float:
        """

        Return the measured humidity.

        """
        raise NotImplementedError()

    def target_humidity_command(self, value: float) -> float:
        """

        Handle target humidity commands.

        """
        raise NotImplementedError()

    def target_humidity_state(self, value: float | None) -> float:
        """

        Return the current target humidity.

        """
        raise NotImplementedError()

    def mode_command(self, value: str) -> str:
        """

        Handle HVAC mode commands.

        """
        raise NotImplementedError()

    def mode_state(self, value: str | None) -> str:
        """

        Return the current HVAC mode.

        """
        raise NotImplementedError()

    def preset_mode_command(self, value: str) -> str:
        """

        Handle preset mode commands.

        """
        raise NotImplementedError()

    def preset_mode_state(self, value: str | None) -> str:
        """

        Return the current preset mode.

        """
        raise NotImplementedError()

    def fan_mode_command(self, value: str) -> str:
        """

        Handle fan mode commands.

        """
        raise NotImplementedError()

    def fan_mode_state(self, value: str | None) -> str:
        """

        Return the current fan mode.

        """
        raise NotImplementedError()

    def swing_mode_command(self, value: str) -> str:
        """

        Handle swing mode commands.

        """
        raise NotImplementedError()

    def swing_mode_state(self, value: str | None) -> str:
        """

        Return the current swing mode.

        """
        raise NotImplementedError()

    def action_state(self, value: str | None) -> str:
        """

        Return the current HVAC action.

        """
        raise NotImplementedError()

    def power_command(self, value: bool) -> bool:
        """

        Handle power toggle commands.

        """
        raise NotImplementedError()

    @classmethod
    def get_capabilities(cls) -> list[Capability]:
        """

        Get the capabilities for the climate control.

        Home Assistant reports measured values on `current_temperature_topic` and
        `current_humidity_topic`, and reports the current action on `action_topic`, so those
        state topics override the default key. The dual setpoints use Home Assistant's
        `temperature_low` and `temperature_high` spellings, which match the default key
        template. Power has a command topic only, as Home Assistant has no
        `power_state_topic`.

        """
        return [
            Capability(
                name="current_temperature",
                converters=ConvertersNumeric,
                state=AnnounceTopicState(key="{capability}_topic"),
                command=None,
            ),
            Capability(name="temperature", converters=ConvertersNumeric),
            Capability(name="temperature_low", converters=ConvertersNumeric),
            Capability(name="temperature_high", converters=ConvertersNumeric),
            Capability(
                name="current_humidity",
                converters=ConvertersNumeric,
                state=AnnounceTopicState(key="{capability}_topic"),
                command=None,
            ),
            Capability(name="target_humidity", converters=ConvertersNumeric),
            Capability(name="mode", converters=ConvertersString),
            Capability(name="preset_mode", converters=ConvertersString),
            Capability(name="fan_mode", converters=ConvertersString),
            Capability(name="swing_mode", converters=ConvertersString),
            Capability(
                name="action",
                converters=ConvertersString,
                state=AnnounceTopicState(key="{capability}_topic"),
                command=None,
            ),
            Capability(name="power", state=None),
        ]
