from __future__ import annotations

from typing import Any, ClassVar

from pydantic import ConfigDict

from corio import dm


class Base(dm.Base):
    """

    Base class for haco objects. Provides model dumping functionality.

    """
    model_config = ConfigDict(arbitrary_types_allowed=True, extra='allow')
    DATA: ClassVar[dict[str, Any]] = {}

    def model_dump(self, *args, **kwargs) -> dict[str, Any]:
        """

        Dump this model for a Home Assistant discovery payload, merging class DATA and
        dropping runtime extra attributes.

        """
        kwargs.setdefault("exclude_none", True)
        exclude = kwargs.pop("exclude", None)
        extra = getattr(self, "__pydantic_extra__", None) or {}
        extra_keys = set(extra.keys())
        if exclude is None:
            exclude = extra_keys
        elif isinstance(exclude, set):
            exclude |= extra_keys
        else:
            exclude = set(exclude) | extra_keys
        # TODO: Confirm whether exclude should also apply to class-level discovery DATA.
        return self.DATA | super().model_dump(*args, exclude=exclude, **kwargs)
