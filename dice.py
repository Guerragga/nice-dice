"""Dice rolling utilities for Nice Dice.

This module contains pure Python logic so it can be tested without Discord.
"""

from __future__ import annotations

from dataclasses import dataclass
import random
import re
from typing import Protocol


MAX_DICE = 100
MAX_SIDES = 1000
MAX_EXPLOSIONS_PER_DIE = 100


class DiceError(ValueError):
    """Raised when a dice expression is invalid."""


class RandomLike(Protocol):
    def randint(self, a: int, b: int) -> int: ...


@dataclass(frozen=True)
class RollPart:
    quantity: int
    sides: int
    rolls: list[int]
    total: int

    @property
    def label(self) -> str:
        return f"{self.quantity}d{self.sides}"


@dataclass(frozen=True)
class ModifierPart:
    value: int

    @property
    def total(self) -> int:
        return self.value


@dataclass(frozen=True)
class RollResult:
    expression: str
    parts: list[RollPart | ModifierPart]
    total: int


_TOKEN_RE = re.compile(r"([+-]?)(\d*d\d+|\d+)", re.IGNORECASE)
_SINGLE_DIE_RE = re.compile(r"^(\d*)d(\d+)$", re.IGNORECASE)


def roll_dice(sides: int, quantity: int = 1, rng: RandomLike | None = None) -> list[int]:
    """Roll ``quantity`` dice with ``sides`` sides."""
    validate_dice(quantity, sides)
    generator = rng or random
    return [generator.randint(1, sides) for _ in range(quantity)]


def validate_dice(quantity: int, sides: int) -> None:
    if quantity < 1:
        raise DiceError("A quantidade de dados precisa ser maior que zero.")
    if sides < 1:
        raise DiceError("O dado precisa ter pelo menos 1 lado.")
    if quantity > MAX_DICE:
        raise DiceError(f"Use no máximo {MAX_DICE} dados por rolagem.")
    if sides > MAX_SIDES:
        raise DiceError(f"Use dados com no máximo {MAX_SIDES} lados.")


def parse_single_die(expression: str) -> tuple[int, int]:
    """Parse expressions like ``d20`` or ``1d20``."""
    cleaned = expression.strip().replace(" ", "")
    match = _SINGLE_DIE_RE.fullmatch(cleaned)
    if not match:
        raise DiceError("Use o formato d20 ou 1d20.")

    quantity = int(match.group(1) or "1")
    sides = int(match.group(2))
    validate_dice(quantity, sides)
    return quantity, sides


def parse_roll_expression(expression: str, rng: RandomLike | None = None) -> RollResult:
    """Parse and roll expressions like ``2d6+3``, ``d20-1`` or ``1d8+1d4+2``."""
    cleaned = expression.strip().replace(" ", "")
    if not cleaned:
        raise DiceError("Informe uma rolagem. Exemplo: 1d20+5")

    parts: list[RollPart | ModifierPart] = []
    position = 0
    has_dice = False

    for match in _TOKEN_RE.finditer(cleaned):
        if match.start() != position:
            raise DiceError("Expressão inválida. Exemplo válido: 2d6+3 ou 1d20-1")

        sign, token = match.groups()
        sign_multiplier = -1 if sign == "-" else 1

        if "d" in token.lower():
            if sign_multiplier < 0:
                raise DiceError("Não subtraia dados diretamente. Use modificadores numéricos, como 1d20-2.")
            quantity_text, sides_text = token.lower().split("d", 1)
            quantity = int(quantity_text or "1")
            sides = int(sides_text)
            rolls = roll_dice(sides=sides, quantity=quantity, rng=rng)
            parts.append(RollPart(quantity=quantity, sides=sides, rolls=rolls, total=sum(rolls)))
            has_dice = True
        else:
            value = sign_multiplier * int(token)
            parts.append(ModifierPart(value=value))

        position = match.end()

    if position != len(cleaned):
        raise DiceError("Expressão inválida. Exemplo válido: 2d6+3 ou 1d20-1")
    if not has_dice:
        raise DiceError("Inclua pelo menos um dado. Exemplo: 1d20+5")

    return RollResult(expression=cleaned, parts=parts, total=sum(part.total for part in parts))


def roll_with_advantage(expression: str, rng: RandomLike | None = None) -> tuple[list[int], int]:
    quantity, sides = parse_single_die(expression)
    if quantity != 1:
        raise DiceError("Vantagem usa apenas 1 dado. Exemplo: d20 ou 1d20.")

    generator = rng or random
    rolls = [generator.randint(1, sides), generator.randint(1, sides)]
    return rolls, max(rolls)


def roll_with_disadvantage(expression: str, rng: RandomLike | None = None) -> tuple[list[int], int]:
    quantity, sides = parse_single_die(expression)
    if quantity != 1:
        raise DiceError("Desvantagem usa apenas 1 dado. Exemplo: d20 ou 1d20.")

    generator = rng or random
    rolls = [generator.randint(1, sides), generator.randint(1, sides)]
    return rolls, min(rolls)


def roll_exploding(expression: str, rng: RandomLike | None = None) -> RollResult:
    quantity, sides = parse_single_die(expression)
    if sides <= 1:
        raise DiceError("Dados explosivos precisam ter pelo menos 2 lados.")

    generator = rng or random
    rolls: list[int] = []

    for _ in range(quantity):
        explosion_count = 0
        while True:
            value = generator.randint(1, sides)
            rolls.append(value)
            if value != sides:
                break
            explosion_count += 1
            if explosion_count >= MAX_EXPLOSIONS_PER_DIE:
                raise DiceError("Limite de explosões atingido. Tente um dado com mais lados.")

    part = RollPart(quantity=quantity, sides=sides, rolls=rolls, total=sum(rolls))
    return RollResult(expression=expression.strip().replace(" ", ""), parts=[part], total=part.total)


def format_roll_result(result: RollResult, *, labels: dict[str, str] | None = None) -> str:
    labels = labels or {}
    result_label = labels.get("result", "Resultado total")
    details_label = labels.get("details", "Detalhes")
    bonus_label = labels.get("bonus", "Bônus")

    lines = [f"**{result_label}:** {result.total}", f"**{details_label}:**"]

    for part in result.parts:
        if isinstance(part, RollPart):
            lines.append(f"- {part.label}: {part.rolls} = {part.total}")
        else:
            sign = "+" if part.value >= 0 else "-"
            lines.append(f"- {bonus_label}: {sign}{abs(part.value)}")

    return "\n".join(lines)