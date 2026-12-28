from haco.base import Base


class Widget(Base):
    """

    Synthetic control-like model with class DATA and optional fields.

    """

    DATA = {'platform': 'widget', 'name': 'shadowed', 'schema': 1}

    name: str
    icon: str | None = None


def test_model_dump_merges_class_data() -> None:
    data = Widget(name='real').model_dump()
    assert data['platform'] == 'widget'
    assert data['schema'] == 1


def test_model_dump_field_values_win_over_class_data() -> None:
    assert Widget(name='real').model_dump()['name'] == 'real'


def test_model_dump_excludes_none_by_default() -> None:
    assert 'icon' not in Widget(name='real').model_dump()


def test_model_dump_keeps_none_when_exclusion_disabled() -> None:
    assert Widget(name='real').model_dump(exclude_none=False)['icon'] is None


def test_model_dump_drops_runtime_extra_attributes() -> None:
    widget = Widget(name='real')
    widget.runtime_hook = lambda: None
    assert 'runtime_hook' not in widget.model_dump()


def test_model_dump_merges_explicit_exclude_with_extras() -> None:
    widget = Widget(name='real')
    widget.runtime_hook = lambda: None
    widget.icon = 'mdi:lamp'
    data = widget.model_dump(exclude={'icon'})
    assert 'icon' not in data
    assert 'runtime_hook' not in data
    assert data['platform'] == 'widget'
