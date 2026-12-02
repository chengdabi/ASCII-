"""ASCII 编码与奇偶校验的核心算法。

本模块不依赖任何 GUI 库，全部是纯函数 / 不可变数据类，便于单元测试，
也方便在命令行或其它前端中复用。

术语约定
--------
数据位：7 位 ASCII 码，D6 为最高位，D0 为最低位；
校验位：P，附加在数据位之后，与数据位一起组成 8 位帧；
偶校验：整个帧（8 位）中 1 的个数为偶数；
奇校验：整个帧（8 位）中 1 的个数为奇数。

示例
----
>>> frame = encode_char("A", PARITY_EVEN)
>>> frame.code
65
>>> frame.data_text
'1000001'
>>> frame.bits
(1, 0, 0, 0, 0, 0, 1, 0)
>>> check_parity(frame.bits, PARITY_EVEN).ok
True
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Iterable, Optional, Sequence

# ---------------------------------------------------------------------------
# 常量
# ---------------------------------------------------------------------------

ASCII_MIN = 0
ASCII_MAX = 127  # 标准 ASCII 为 7 位，取值 0~127

PARITY_EVEN = "even"
PARITY_ODD = "odd"

PARITY_LABELS = {
    PARITY_EVEN: "偶校验",
    PARITY_ODD: "奇校验",
}

_BIT_WIDTH = 7


class AsciiError(ValueError):
    """输入的字符无法用 7 位 ASCII 表示。"""


# ---------------------------------------------------------------------------
# 数据类
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Frame:
    """一个完整的 8 位发送帧：7 位数据 + 1 位校验。"""

    char: str
    code: int
    mode: str
    data_bits: tuple[int, ...]
    parity_bit: int

    @property
    def bits(self) -> tuple[int, ...]:
        """完整的 8 位帧（数据位在前，校验位在最后）。"""
        return (*self.data_bits, self.parity_bit)

    @property
    def data_text(self) -> str:
        """7 位数据位，紧凑的二进制字符串，如 ``'1000001'``。"""
        return "".join(str(bit) for bit in self.data_bits)

    @property
    def frame_text(self) -> str:
        """8 位帧，紧凑的二进制字符串，如 ``'10000010'``。"""
        return "".join(str(bit) for bit in self.bits)

    @property
    def spaced_frame_text(self) -> str:
        """8 位帧，位与位之间用空格分隔，便于阅读。"""
        return " ".join(str(bit) for bit in self.bits)

    @property
    def hex_text(self) -> str:
        return f"{self.code:02X}"

    @property
    def ones(self) -> int:
        """帧中 1 的个数（含校验位）。"""
        return sum(self.bits)


@dataclass(frozen=True)
class CheckResult:
    """接收端对一帧的校验结果。"""

    mode: str
    bits: tuple[int, ...]
    ones: int
    ok: bool

    @property
    def received_text(self) -> str:
        return " ".join(str(bit) for bit in self.bits)

    @property
    def ones_parity_text(self) -> str:
        """1 的个数的奇偶性，如 ``'偶数'``。"""
        return "偶数" if self.ones % 2 == 0 else "奇数"

    @property
    def expected_parity_text(self) -> str:
        return "偶数" if self.mode == PARITY_EVEN else "奇数"

    @property
    def mode_label(self) -> str:
        return PARITY_LABELS.get(self.mode, self.mode)


# ---------------------------------------------------------------------------
# 基础工具
# ---------------------------------------------------------------------------


def validate_mode(mode: str) -> str:
    """校验并返回合法的校验方式，避免拼写错误悄悄传播。"""
    if mode not in PARITY_LABELS:
        raise ValueError(f"未知的校验方式：{mode!r}（应为 'even' 或 'odd'）")
    return mode


def int_to_bits(value: int, width: int = _BIT_WIDTH) -> tuple[int, ...]:
    """把整数转成定长的二进制位元组（高位在前）。"""
    if value < 0:
        raise ValueError("value 不能为负数")
    if value >= (1 << width):
        raise ValueError(f"{value} 超出 {width} 位二进制能表示的范围")
    return tuple(int(ch) for ch in f"{value:0{width}b}")


def bits_to_int(bits: Sequence[int]) -> int:
    """把高位在前的位序列还原为整数。"""
    value = 0
    for bit in bits:
        value = (value << 1) | (1 if bit else 0)
    return value


def count_ones(bits: Iterable[int]) -> int:
    """统计 1 的个数，接收端与发送端共用同一套口径。"""
    return sum(1 for bit in bits if bit)


def parity_bit_for(data_bits: Sequence[int], mode: str) -> int:
    """根据数据位计算校验位。

    偶校验：让数据位与校验位中 1 的总数为偶数；
    奇校验：让 1 的总数为奇数。
    等价于：校验位 = 数据位中 1 的个数对 2 取模（偶校验），奇校验再取反。
    """
    validate_mode(mode)
    ones = count_ones(data_bits)
    if mode == PARITY_EVEN:
        return ones % 2
    return 1 - ones % 2


# ---------------------------------------------------------------------------
# 编码
# ---------------------------------------------------------------------------


def char_to_code(char: str) -> int:
    """取字符的 ASCII 码值，并检查是否在 7 位 ASCII 范围内。"""
    if len(char) != 1:
        raise AsciiError(f"一次只能编码一个字符，收到：{char!r}")
    code = ord(char)
    if not ASCII_MIN <= code <= ASCII_MAX:
        raise AsciiError(
            f"字符 {char!r} 的码值为 {code}，超出 7 位 ASCII 范围（0~127）。"
        )
    return code


def encode_char(char: str, mode: str = PARITY_EVEN) -> Frame:
    """把一个字符编码成 8 位帧（7 位数据 + 1 位校验）。"""
    validate_mode(mode)
    code = char_to_code(char)
    data_bits = int_to_bits(code)
    return Frame(
        char=char,
        code=code,
        mode=mode,
        data_bits=data_bits,
        parity_bit=parity_bit_for(data_bits, mode),
    )


def encode_text(text: str, mode: str = PARITY_EVEN) -> list[Frame]:
    """把一段文本编码为帧列表。

    遇到无法表示的字符时抛出 :class:`AsciiError`，并在信息中给出行号，
    方便界面直接展示给用户。
    """
    validate_mode(mode)
    if not text:
        raise AsciiError("文本为空，没有可编码的字符。")
    frames: list[Frame] = []
    for index, char in enumerate(text, start=1):
        try:
            frames.append(encode_char(char, mode))
        except AsciiError as exc:
            raise AsciiError(f"第 {index} 个字符出错：{exc}") from exc
    return frames


# ---------------------------------------------------------------------------
# 校验与噪声
# ---------------------------------------------------------------------------


def check_parity(bits: Sequence[int], mode: str = PARITY_EVEN) -> CheckResult:
    """接收端重新统计 1 的个数，判断是否符合约定的奇偶性。"""
    validate_mode(mode)
    ones = count_ones(bits)
    if mode == PARITY_EVEN:
        ok = ones % 2 == 0
    else:
        ok = ones % 2 == 1
    return CheckResult(mode=mode, bits=tuple(bits), ones=ones, ok=ok)


def flip_bit(bits: Sequence[int], index: int) -> tuple[int, ...]:
    """翻转指定下标的位，返回新的位序列（不修改入参）。"""
    if not 0 <= index < len(bits):
        raise IndexError(f"位下标 {index} 越界（共 {len(bits)} 位）")
    result = list(bits)
    result[index] ^= 1
    return tuple(result)


def random_bit_error(
    bits: Sequence[int], rng: Optional[random.Random] = None
) -> tuple[tuple[int, ...], int]:
    """随机翻转一位，模拟信道噪声，返回（新位序列, 被翻转的下标）。"""
    chooser = rng or random
    index = chooser.randrange(len(bits))
    return flip_bit(bits, index), index


def describe_bit_index(index: int) -> str:
    """把 0~7 的下标翻译成 D6~D0 / P 的说明。"""
    if index == 7:
        return "P（校验位）"
    return f"D{6 - index}"
