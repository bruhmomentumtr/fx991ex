"""Comprehensive scientific & engineering unit converter + natural query support."""

from __future__ import annotations

import math
import re

# Linear categories: unit -> factor to SI base unit
UNIT_CATEGORIES: dict[str, dict[str, float]] = {
    "Length / Uzunluk": {
        "m": 1.0,
        "km": 1000.0,
        "cm": 0.01,
        "mm": 0.001,
        "um": 1e-6,
        "nm": 1e-9,
        "in": 0.0254,
        "ft": 0.3048,
        "yd": 0.9144,
        "mi": 1609.344,
        "nmi": 1852.0,
        "au": 1.495978707e11,
        "ly": 9.4607304725808e15,
    },
    "Mass / Kütle": {
        "kg": 1.0,
        "g": 1e-3,
        "mg": 1e-6,
        "ug": 1e-9,
        "t": 1000.0,
        "lb": 0.45359237,
        "oz": 0.028349523125,
        "st": 6.35029318,
        "ct": 2e-4,
        "u": 1.6605390666e-27,
    },
    "Time / Zaman": {
        "s": 1.0,
        "ms": 1e-3,
        "us": 1e-6,
        "ns": 1e-9,
        "min": 60.0,
        "h": 3600.0,
        "day": 86400.0,
        "week": 604800.0,
        "year": 31557600.0,
    },
    "Speed / Hız": {
        "m/s": 1.0,
        "km/h": 1.0 / 3.6,
        "mph": 0.44704,
        "ft/s": 0.3048,
        "knot": 1852.0 / 3600.0,
        "mach": 340.29,
        "c": 299792458.0,
    },
    "Area / Alan": {
        "m2": 1.0,
        "km2": 1e6,
        "cm2": 1e-4,
        "mm2": 1e-6,
        "ha": 1e4,
        "acre": 4046.8564224,
        "ft2": 0.09290304,
        "in2": 0.00064516,
        "mi2": 2589988.110336,
    },
    "Volume / Hacim": {
        "m3": 1.0,
        "L": 1e-3,
        "mL": 1e-6,
        "cm3": 1e-6,
        "gal": 0.003785411784,
        "qt": 0.000946352946,
        "pt": 0.000473176473,
        "fl_oz": 2.95735295625e-5,
        "ft3": 0.028316846592,
        "in3": 1.6387064e-5,
        "bbl": 0.158987294928,
    },
    "Force / Kuvvet": {
        "N": 1.0,
        "kN": 1e3,
        "MN": 1e6,
        "dyn": 1e-5,
        "kgf": 9.80665,
        "lbf": 4.4482216152605,
    },
    "Pressure / Basınç": {
        "Pa": 1.0,
        "kPa": 1e3,
        "MPa": 1e6,
        "bar": 1e5,
        "mbar": 100.0,
        "atm": 101325.0,
        "psi": 6894.757293168,
        "mmHg": 133.322387415,
        "torr": 101325.0 / 760.0,
    },
    "Energy / Enerji": {
        "J": 1.0,
        "kJ": 1e3,
        "MJ": 1e6,
        "cal": 4.184,
        "kcal": 4184.0,
        "Wh": 3600.0,
        "kWh": 3.6e6,
        "eV": 1.602176634e-19,
        "MeV": 1.602176634e-13,
        "BTU": 1055.05585262,
        "erg": 1e-7,
    },
    "Power / Güç": {
        "W": 1.0,
        "mW": 1e-3,
        "kW": 1e3,
        "MW": 1e6,
        "hp": 745.6998715822702,
        "PS": 735.49875,
        "BTU/h": 0.29307107,
    },
    "Frequency / Frekans": {
        "Hz": 1.0,
        "kHz": 1e3,
        "MHz": 1e6,
        "GHz": 1e9,
        "rpm": 1.0 / 60.0,
    },
    "Angle / Açı": {
        "rad": 1.0,
        "deg": math.pi / 180.0,
        "grad": math.pi / 200.0,
        "arcmin": math.pi / 10800.0,
        "arcsec": math.pi / 648000.0,
        "turn": 2 * math.pi,
    },
    "Data / Veri": {
        "B": 1.0,
        "bit": 0.125,
        "KB": 1024.0,
        "MB": 1024.0**2,
        "GB": 1024.0**3,
        "TB": 1024.0**4,
        "PB": 1024.0**5,
        "kB_SI": 1000.0,
        "MB_SI": 1e6,
        "GB_SI": 1e9,
    },
    "Temperature / Sıcaklık": {
        "C": 1.0,
        "F": 1.0,
        "K": 1.0,
        "R": 1.0,
    },
}

# Friendly aliases for natural-language queries ("120 km/h to m/s", "5 miles in km", "100 F to C")
UNIT_ALIASES: dict[str, tuple[str, str]] = {}
for _cat, _units in UNIT_CATEGORIES.items():
    for _u in _units:
        UNIT_ALIASES[_u.lower()] = (_cat, _u)

_EXTRA_ALIASES = {
    "meter": ("Length / Uzunluk", "m"),
    "meters": ("Length / Uzunluk", "m"),
    "metre": ("Length / Uzunluk", "m"),
    "kilometer": ("Length / Uzunluk", "km"),
    "kilometers": ("Length / Uzunluk", "km"),
    "inch": ("Length / Uzunluk", "in"),
    "inches": ("Length / Uzunluk", "in"),
    "foot": ("Length / Uzunluk", "ft"),
    "feet": ("Length / Uzunluk", "ft"),
    "yard": ("Length / Uzunluk", "yd"),
    "yards": ("Length / Uzunluk", "yd"),
    "mile": ("Length / Uzunluk", "mi"),
    "miles": ("Length / Uzunluk", "mi"),
    "mil": ("Length / Uzunluk", "mi"),
    "gram": ("Mass / Kütle", "g"),
    "grams": ("Mass / Kütle", "g"),
    "kilogram": ("Mass / Kütle", "kg"),
    "pound": ("Mass / Kütle", "lb"),
    "pounds": ("Mass / Kütle", "lb"),
    "lbs": ("Mass / Kütle", "lb"),
    "ounce": ("Mass / Kütle", "oz"),
    "ton": ("Mass / Kütle", "t"),
    "second": ("Time / Zaman", "s"),
    "seconds": ("Time / Zaman", "s"),
    "sec": ("Time / Zaman", "s"),
    "minute": ("Time / Zaman", "min"),
    "minutes": ("Time / Zaman", "min"),
    "hour": ("Time / Zaman", "h"),
    "hours": ("Time / Zaman", "h"),
    "hr": ("Time / Zaman", "h"),
    "days": ("Time / Zaman", "day"),
    "kmh": ("Speed / Hız", "km/h"),
    "kph": ("Speed / Hız", "km/h"),
    "mps": ("Speed / Hız", "m/s"),
    "knots": ("Speed / Hız", "knot"),
    "liter": ("Volume / Hacim", "L"),
    "liters": ("Volume / Hacim", "L"),
    "litre": ("Volume / Hacim", "L"),
    "gallon": ("Volume / Hacim", "gal"),
    "gallons": ("Volume / Hacim", "gal"),
    "celsius": ("Temperature / Sıcaklık", "C"),
    "°c": ("Temperature / Sıcaklık", "C"),
    "fahrenheit": ("Temperature / Sıcaklık", "F"),
    "°f": ("Temperature / Sıcaklık", "F"),
    "kelvin": ("Temperature / Sıcaklık", "K"),
    "rankine": ("Temperature / Sıcaklık", "R"),
    "joule": ("Energy / Enerji", "J"),
    "joules": ("Energy / Enerji", "J"),
    "watt": ("Power / Güç", "W"),
    "watts": ("Power / Güç", "W"),
    "degree": ("Angle / Açı", "deg"),
    "degrees": ("Angle / Açı", "deg"),
    "radian": ("Angle / Açı", "rad"),
    "radians": ("Angle / Açı", "rad"),
    "byte": ("Data / Veri", "B"),
    "bytes": ("Data / Veri", "B"),
    "kb": ("Data / Veri", "KB"),
    "mb": ("Data / Veri", "MB"),
    "gb": ("Data / Veri", "GB"),
    "tb": ("Data / Veri", "TB"),
}
UNIT_ALIASES.update(_EXTRA_ALIASES)


def convert_temperature(value: float, from_u: str, to_u: str) -> float:
    fu, tu = from_u.upper(), to_u.upper()
    if fu == "C":
        c = value
    elif fu == "F":
        c = (value - 32.0) * 5.0 / 9.0
    elif fu == "K":
        c = value - 273.15
    elif fu == "R":
        c = (value - 491.67) * 5.0 / 9.0
    else:
        raise ValueError(f"Unknown temperature unit: {from_u}")

    if tu == "C":
        return c
    if tu == "F":
        return c * 9.0 / 5.0 + 32.0
    if tu == "K":
        return c + 273.15
    if tu == "R":
        return (c + 273.15) * 9.0 / 5.0
    raise ValueError(f"Unknown temperature unit: {to_u}")


def convert_unit(value: float, from_unit: str, to_unit: str, category: str | None = None) -> float:
    if category == "Temperature / Sıcaklık" or (
        from_unit.upper() in {"C", "F", "K", "R"} and to_unit.upper() in {"C", "F", "K", "R"} and category is None
    ):
        return convert_temperature(value, from_unit, to_unit)

    if category is None:
        a = UNIT_ALIASES.get(from_unit.lower())
        b = UNIT_ALIASES.get(to_unit.lower())
        if not a or not b:
            raise ValueError(f"Unknown units: {from_unit} -> {to_unit}")
        if a[0] != b[0]:
            raise ValueError(f"Incompatible categories: {a[0]} vs {b[0]}")
        category, from_unit, to_unit = a[0], a[1], b[1]

    if category == "Temperature / Sıcaklık":
        return convert_temperature(value, from_unit, to_unit)

    table = UNIT_CATEGORIES[category]
    base_val = value * table[from_unit]
    return base_val / table[to_unit]


def try_parse_unit_query(query: str) -> tuple[float, str, str, float, str] | None:
    """Parse natural queries like '120 km/h to m/s', '100 F in C', '5 miles -> km'."""
    m = re.match(
        r"^\s*(?:convert\s+|çevir\s+)?(-?\d+(?:\.\d+)?(?:e[+-]?\d+)?)\s*([A-Za-z°/_0-9]+)\s+(?:to|in|->|=>|kaç)\s+([A-Za-z°/_0-9]+)\s*$",
        query.strip(),
        re.IGNORECASE,
    )
    if not m:
        return None
    val = float(m.group(1))
    u1_raw, u2_raw = m.group(2), m.group(3)
    a = UNIT_ALIASES.get(u1_raw.lower())
    b = UNIT_ALIASES.get(u2_raw.lower())
    if not a or not b or a[0] != b[0]:
        return None
    res = convert_unit(val, a[1], b[1], category=a[0])
    return val, a[1], b[1], res, a[0]
