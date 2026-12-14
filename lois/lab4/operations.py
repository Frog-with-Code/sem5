#########################################################################################################################################
# Индивидуальная практическая работа 2 по дисциплине ЛОИС
# Выполнена студентами группы 421702 БГУИР Шумиловым Артемом Андреевичем, Пушистовой Екатериной Сергеевной, Ященко Александрой Вадимовной
# Модуль логических операций (Вариант 1: t-норма min, импликация Гёделя, max-min композиция)
# Версия 2.0 от 03.12.2026 (переход на Decimal для точных вычислений)
#
# Практикум по логическим основам интеллектуальных систем / В. В. Голенков и др. — Минск: БГУИР, 2011.
#########################################################################################################################################

from collections.abc import Sequence
from decimal import Decimal

ZERO = Decimal(0)
ONE = Decimal(1)


def format_decimal(value: Decimal, precision: int = 4) -> str:
    """Форматирует Decimal с фиксированным числом знаков после запятой (по умолчанию 4)."""
    return f"{value:.{precision}f}"


def godel_implication(a: Decimal, b: Decimal) -> Decimal:
    """Нечёткая импликация Гёделя: 1 при a <= b, иначе b."""
    return ONE if a <= b else b


def t_norm_min(a: Decimal, b: Decimal) -> Decimal:
    """Треугольная норма минимума (нечёткая конъюнкция)."""
    return min(a, b)


def max_min_composition_row(
    row: Sequence[Decimal],
    premise_vector: Sequence[Decimal],
) -> Decimal:
    """Вычисляет один элемент выходного вектора B для конкретной строки матрицы R."""
    if len(row) != len(premise_vector):
        raise ValueError(
            f"Несовпадение размерностей: длина строки матрицы ({len(row)}) "
            f"не равна длине вектора посылки ({len(premise_vector)})."
        )
    if not row:
        raise ValueError("Строка матрицы и вектор посылки не могут быть пустыми.")

    return max(min(r, x) for r, x in zip(row, premise_vector))


def max_min_composition(
    rule_matrix: Sequence[Sequence[Decimal]],
    premise_vector: Sequence[Decimal],
) -> list[Decimal]:
    """Вычисляет вектор следствия B = R o X для проверки решений."""
    return [max_min_composition_row(row, premise_vector) for row in rule_matrix]
