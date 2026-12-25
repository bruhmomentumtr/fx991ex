"""Programmer Base-N (DEC/HEX/BIN/OCT), bitwise ops & IEEE-754 inspector (Casio Mode 3)."""

from __future__ import annotations

import struct
from dataclasses import dataclass


@dataclass
class BaseNReport:
    signed_value: int
    unsigned_value: int
    bit_width: int
    dec_signed: str
    dec_unsigned: str
    hex_str: str
    bin_str: str
    bin_grouped: str
    oct_str: str
    ascii_char: str


def mask_for_bits(bits: int) -> int:
    return (1 << bits) - 1


def to_signed(val: int, bits: int) -> int:
    val &= mask_for_bits(bits)
    if val >= (1 << (bits - 1)):
        val -= 1 << bits
    return val


def parse_base_int(text: str, base: int) -> int:
    cleaned = text.strip().replace("_", "").replace(" ", "")
    if not cleaned:
        return 0
    if base == 16 and cleaned.lower().startswith("0x"):
        cleaned = cleaned[2:]
    elif base == 2 and cleaned.lower().startswith("0b"):
        cleaned = cleaned[2:]
    elif base == 8 and cleaned.lower().startswith("0o"):
        cleaned = cleaned[2:]
    return int(cleaned, base)


def format_base_n(value: int, bit_width: int = 32) -> BaseNReport:
    mask = mask_for_bits(bit_width)
    uval = value & mask
    sval = to_signed(uval, bit_width)
    hex_digits = bit_width // 4
    hex_str = f"0x{uval:0{hex_digits}X}"
    bin_raw = f"{uval:0{bit_width}b}"
    bin_grouped = " ".join(bin_raw[i : i + 4] for i in range(0, len(bin_raw), 4))
    oct_str = f"0o{uval:o}"
    ascii_char = repr(chr(uval)) if 32 <= uval <= 126 else "—"

    return BaseNReport(
        signed_value=sval,
        unsigned_value=uval,
        bit_width=bit_width,
        dec_signed=str(sval),
        dec_unsigned=str(uval),
        hex_str=hex_str,
        bin_str=bin_raw,
        bin_grouped=bin_grouped,
        oct_str=oct_str,
        ascii_char=ascii_char,
    )


def bitwise_op(a: int, b: int, op: str, bit_width: int = 32) -> BaseNReport:
    mask = mask_for_bits(bit_width)
    ua, ub = a & mask, b & mask
    op_u = op.upper()
    if op_u == "AND":
        res = ua & ub
    elif op_u == "OR":
        res = ua | ub
    elif op_u == "XOR":
        res = ua ^ ub
    elif op_u == "XNOR":
        res = ~(ua ^ ub) & mask
    elif op_u == "NAND":
        res = ~(ua & ub) & mask
    elif op_u == "NOR":
        res = ~(ua | ub) & mask
    elif op_u == "NOT":
        res = (~ua) & mask
    elif op_u == "NEG":
        res = (-to_signed(ua, bit_width)) & mask
    elif op_u == "SHL":
        res = (ua << (ub % bit_width)) & mask
    elif op_u == "SHR":
        res = ua >> (ub % bit_width)
    elif op_u == "ADD":
        res = (ua + ub) & mask
    elif op_u == "SUB":
        res = (ua - ub) & mask
    elif op_u == "MUL":
        res = (ua * ub) & mask
    elif op_u == "DIV":
        if to_signed(ub, bit_width) == 0:
            raise ZeroDivisionError("Division by zero")
        res = int(to_signed(ua, bit_width) / to_signed(ub, bit_width)) & mask
    else:
        raise ValueError(f"Unknown Base-N op: {op}")
    return format_base_n(res, bit_width)


@dataclass
class IEEE754Report:
    value: float
    bits: int
    sign_bit: str
    exponent_bits: str
    mantissa_bits: str
    exponent_unbiased: int
    hex_repr: str
    full_binary: str


def inspect_ieee754(value: float, double_precision: bool = False) -> IEEE754Report:
    """Break down a floating-point number into IEEE-754 sign, exponent, mantissa."""
    if not double_precision:
        packed = struct.pack(">f", float(value))
        ival = struct.unpack(">I", packed)[0]
        bits_str = f"{ival:032b}"
        sign = bits_str[0]
        exp_b = bits_str[1:9]
        mant_b = bits_str[9:]
        exp_val = int(exp_b, 2) - 127
        hex_r = f"0x{ival:08X}"
        return IEEE754Report(value, 32, sign, exp_b, mant_b, exp_val, hex_r, bits_str)

    packed = struct.pack(">d", float(value))
    ival = struct.unpack(">Q", packed)[0]
    bits_str = f"{ival:064b}"
    sign = bits_str[0]
    exp_b = bits_str[1:12]
    mant_b = bits_str[12:]
    exp_val = int(exp_b, 2) - 1023
    hex_r = f"0x{ival:016X}"
    return IEEE754Report(value, 64, sign, exp_b, mant_b, exp_val, hex_r, bits_str)
