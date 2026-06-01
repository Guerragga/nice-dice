import unittest

from dice import DiceError, format_roll_result, parse_roll_expression, roll_exploding, roll_with_advantage, roll_with_disadvantage


class FixedRng:
    def __init__(self, values):
        self.values = list(values)

    def randint(self, a, b):
        if not self.values:
            raise AssertionError("No more fixed values")
        value = self.values.pop(0)
        if not a <= value <= b:
            raise AssertionError(f"Value {value} outside range {a}-{b}")
        return value


class DiceTests(unittest.TestCase):
    def test_roll_expression_with_bonus(self):
        result = parse_roll_expression("2d6+3", rng=FixedRng([4, 2]))
        self.assertEqual(result.total, 9)
        self.assertEqual(format_roll_result(result).splitlines()[0], "**Resultado total:** 9")

    def test_roll_expression_with_negative_modifier_and_multiple_dice(self):
        result = parse_roll_expression("1d20-2+1d4", rng=FixedRng([15, 3]))
        self.assertEqual(result.total, 16)

    def test_invalid_expression(self):
        with self.assertRaises(DiceError):
            parse_roll_expression("abc")

    def test_advantage(self):
        rolls, total = roll_with_advantage("d20", rng=FixedRng([7, 18]))
        self.assertEqual(rolls, [7, 18])
        self.assertEqual(total, 18)

    def test_disadvantage(self):
        rolls, total = roll_with_disadvantage("d20", rng=FixedRng([7, 18]))
        self.assertEqual(rolls, [7, 18])
        self.assertEqual(total, 7)

    def test_exploding_dice(self):
        result = roll_exploding("1d6", rng=FixedRng([6, 6, 2]))
        self.assertEqual(result.total, 14)

    def test_exploding_d1_is_blocked(self):
        with self.assertRaises(DiceError):
            roll_exploding("1d1", rng=FixedRng([1]))


if __name__ == "__main__":
    unittest.main()