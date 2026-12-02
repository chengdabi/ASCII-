"""核心算法单元测试。

运行方式（项目根目录）：
    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from ascii_parity.core import (  # noqa: E402
    PARITY_EVEN,
    PARITY_ODD,
    AsciiError,
    bits_to_int,
    char_to_code,
    check_parity,
    count_ones,
    encode_char,
    encode_text,
    flip_bit,
    int_to_bits,
    parity_bit_for,
    random_bit_error,
)


class TestBitHelpers(unittest.TestCase):
    def test_int_to_bits_is_seven_bits_msb_first(self):
        self.assertEqual(int_to_bits(0), (0, 0, 0, 0, 0, 0, 0))
        self.assertEqual(int_to_bits(1), (0, 0, 0, 0, 0, 0, 1))
        self.assertEqual(int_to_bits(65), (1, 0, 0, 0, 0, 0, 1))
        self.assertEqual(int_to_bits(127), (1, 1, 1, 1, 1, 1, 1))

    def test_int_to_bits_rejects_out_of_range(self):
        with self.assertRaises(ValueError):
            int_to_bits(128)
        with self.assertRaises(ValueError):
            int_to_bits(-1)

    def test_bits_to_int_round_trip(self):
        for value in (0, 1, 32, 65, 97, 126, 127):
            self.assertEqual(bits_to_int(int_to_bits(value)), value)

    def test_count_ones(self):
        self.assertEqual(count_ones((1, 0, 0, 0, 0, 0, 1)), 2)
        self.assertEqual(count_ones((0, 0, 0, 0, 0, 0, 0)), 0)


class TestParityBit(unittest.TestCase):
    def test_even_parity_makes_total_even(self):
        # 'A' = 65 = 1000001，数据位中有 2 个 1
        data = int_to_bits(65)
        self.assertEqual(parity_bit_for(data, PARITY_EVEN), 0)
        self.assertEqual(parity_bit_for(data, PARITY_ODD), 1)

    def test_odd_number_of_ones(self):
        # 'a' = 97 = 1100001，数据位中有 3 个 1
        data = int_to_bits(97)
        self.assertEqual(parity_bit_for(data, PARITY_EVEN), 1)
        self.assertEqual(parity_bit_for(data, PARITY_ODD), 0)

    def test_total_ones_parity_matches_mode(self):
        for code in range(0, 128):
            data = int_to_bits(code)
            for mode, even in ((PARITY_EVEN, True), (PARITY_ODD, False)):
                total = count_ones(data) + parity_bit_for(data, mode)
                self.assertEqual(total % 2 == 0, even, msg=f"code={code} mode={mode}")

    def test_unknown_mode_rejected(self):
        with self.assertRaises(ValueError):
            parity_bit_for(int_to_bits(65), "nonsense")


class TestEncode(unittest.TestCase):
    def test_encode_a_even(self):
        frame = encode_char("A", PARITY_EVEN)
        self.assertEqual(frame.code, 65)
        self.assertEqual(frame.data_text, "1000001")
        self.assertEqual(frame.parity_bit, 0)
        self.assertEqual(frame.bits, (1, 0, 0, 0, 0, 0, 1, 0))
        self.assertEqual(frame.frame_text, "10000010")
        self.assertEqual(frame.hex_text, "41")

    def test_encode_space(self):
        frame = encode_char(" ", PARITY_EVEN)
        self.assertEqual(frame.code, 32)
        self.assertEqual(frame.data_text, "0100000")
        self.assertEqual(frame.ones, 2)

    def test_encode_text_keeps_order(self):
        frames = encode_text("Hi!", PARITY_EVEN)
        self.assertEqual([f.char for f in frames], ["H", "i", "!"])
        self.assertEqual([f.code for f in frames], [72, 105, 33])

    def test_non_ascii_rejected(self):
        with self.assertRaises(AsciiError):
            encode_char("中", PARITY_EVEN)

    def test_error_message_contains_position(self):
        with self.assertRaises(AsciiError) as ctx:
            encode_text("AB中", PARITY_EVEN)
        self.assertIn("第 3 个字符", str(ctx.exception))

    def test_char_to_code_rejects_multi_char(self):
        with self.assertRaises(AsciiError):
            char_to_code("AB")


class TestCheck(unittest.TestCase):
    def test_clean_frame_passes(self):
        for char in "Hello, ASCII 127!":
            frame = encode_char(char, PARITY_EVEN)
            self.assertTrue(check_parity(frame.bits, PARITY_EVEN).ok)

    def test_single_bit_error_detected(self):
        frame = encode_char("A", PARITY_EVEN)
        for index in range(8):
            broken = flip_bit(frame.bits, index)
            result = check_parity(broken, PARITY_EVEN)
            self.assertFalse(result.ok, msg=f"翻转第 {index} 位后应被发现")

    def test_two_bit_errors_can_escape(self):
        # 奇偶校验的经典局限：偶数个比特翻转无法被发现
        frame = encode_char("A", PARITY_EVEN)
        broken = flip_bit(flip_bit(frame.bits, 0), 1)
        self.assertTrue(check_parity(broken, PARITY_EVEN).ok)

    def test_odd_parity_detection(self):
        frame = encode_char("A", PARITY_ODD)
        self.assertTrue(check_parity(frame.bits, PARITY_ODD).ok)
        self.assertFalse(check_parity(flip_bit(frame.bits, 5), PARITY_ODD).ok)

    def test_flip_bit_index_guard(self):
        with self.assertRaises(IndexError):
            flip_bit((0, 0, 0), 5)

    def test_random_bit_error(self):
        bits = encode_char("Z", PARITY_EVEN).bits
        new_bits, index = random_bit_error(bits, random.Random(7))
        self.assertEqual(len(new_bits), 8)
        self.assertTrue(0 <= index < 8)
        self.assertEqual(sum(new_bits) != sum(bits), True)
        self.assertFalse(check_parity(new_bits, PARITY_EVEN).ok)


if __name__ == "__main__":
    unittest.main()
