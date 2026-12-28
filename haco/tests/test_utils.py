import random
import string

import pytest

from haco.utils import (
    ConvertersBool,
    ConvertersNumeric,
    ConvertersString,
    get_prefix,
    sanitize_name,
)

SAFE = set(string.ascii_lowercase + string.digits)
SEPARATORS = set('_- /')
FUZZ_ALPHABET = string.printable + chr(252) + chr(8212) + chr(10003)
FUZZ_SEED = 20261227


@pytest.mark.parametrize(
    ('raw', 'expected'),
    [
        ('Alpha Beta', 'alpha-beta'),
        ('A/B_C-D', 'a-b-c-d'),
        ('Widget 42!', 'widget-42'),
        ('Uénicode ✓ ok', 'unicode--ok'),
        ('  spaced  ', '--spaced--'),
    ],
)
def test_sanitize_name_maps_separators_and_drops_unsafe(raw: str, expected: str) -> None:
    assert sanitize_name(raw) == expected


@pytest.mark.parametrize('raw', ['', '!!!', '\u2713\u2713'])
def test_sanitize_name_rejects_results_that_would_be_empty(raw: str) -> None:
    with pytest.raises(ValueError):
        sanitize_name(raw)


def test_sanitize_name_fuzz_preserves_invariants() -> None:
    rng = random.Random(FUZZ_SEED)
    for _ in range(400):
        raw = ''.join(rng.choice(FUZZ_ALPHABET) for _ in range(rng.randint(0, 40)))
        has_kept = any(c in SAFE | SEPARATORS for c in raw.lower())
        if not has_kept:
            with pytest.raises(ValueError):
                sanitize_name(raw)
            continue

        out = sanitize_name(raw)
        assert out
        assert all(c in SAFE or c == '-' for c in out)
        assert sanitize_name(out) == out


@pytest.mark.parametrize(('raw', 'expected'), [('ON', True), ('off', False), ('yes', True), ('', False)])
def test_converters_bool_command_parses_wire_values(raw: str, expected: bool) -> None:
    assert ConvertersBool.command(raw) is expected


def test_converters_bool_round_trips_wire_values() -> None:
    for raw in ('ON', 'OFF', 'on', 'off'):
        assert ConvertersBool.state(ConvertersBool.command(raw)) == raw.upper()


def test_converters_numeric_round_trips_seeded_values() -> None:
    rng = random.Random(FUZZ_SEED)
    values = [rng.randint(-10**9, 10**9) for _ in range(50)] + [rng.uniform(-1e6, 1e6) for _ in range(50)]
    for value in values:
        assert ConvertersNumeric.command(ConvertersNumeric.state(value)) == pytest.approx(value)


def test_converters_string_preserves_text() -> None:
    assert ConvertersString.command('any text') == 'any text'
    assert ConvertersString.state('any text') == 'any text'


@pytest.mark.parametrize(('io', 'expected'), [('state', 'ST'), ('command', 'CO'), ('x', 'X')])
def test_get_prefix_uppercases_first_two(io: str, expected: str) -> None:
    assert get_prefix(io) == expected
