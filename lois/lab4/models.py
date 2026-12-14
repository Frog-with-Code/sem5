#########################################################################################################################################
# Индивидуальная практическая работа 2 по дисциплине ЛОИС
# Выполнена студентами группы 421702 БГУИР Шумиловым Артемом Андреевичем, Пушистовой Екатериной Сергеевной, Ященко Александрой Вадимовной
# Модуль структур данных: интервалы, блоки решений, входная база знаний и результат обратного нечёткого вывода
# Версия 1.1 от 03.12.2026 (формат вывода приведён к виду {<x_i, [low, high]>, ...})
#
# Практикум по логическим основам интеллектуальных систем / В. В. Голенков и др. — Минск: БГУИР, 2011.
#########################################################################################################################################

from dataclasses import dataclass
from decimal import Decimal
from typing import NamedTuple

from .operations import format_decimal


@dataclass(frozen=True)
class Interval:
    """Замкнутый интервал [lower, upper] возможных степеней принадлежности."""

    lower: Decimal
    upper: Decimal

    def __post_init__(self):
        if self.lower > self.upper:
            raise ValueError(
                f"Некорректный интервал: нижняя граница {self.lower} больше верхней {self.upper}."
            )

    def __str__(self) -> str:
        return f"[{format_decimal(self.lower)}, {format_decimal(self.upper)}]"


@dataclass(frozen=True)
class SolutionBox:
    """
    Один интервальный набор решений для всех аргументов посылки:
    {<x1, [l_1, u_1]>, <x2, [l_2, u_2]>, ...}.
    """

    intervals: tuple[Interval, ...]

    def format_as_fuzzy_set(self, first_domain: list[str]) -> str:
        if len(first_domain) != len(self.intervals):
            raise ValueError(
                "Несовпадение размерностей: количество интервалов должно "
                "соответствовать количеству аргументов посылки."
            )

        pairs = [
            f"<{elem}, {interval}>"
            for elem, interval in zip(first_domain, self.intervals)
        ]
        return "{" + ", ".join(pairs) + "}"


@dataclass
class InverseKnowledgeBase:
    """Структура данных входной базы знаний для обратного нечёткого вывода."""

    premise_name: str
    first_domain: list[str]
    second_domain: list[str]
    consequent_degrees: list[Decimal]
    # Матрица правила размера m x n:
    # rule_matrix[j][i] = R(first_domain[i], second_domain[j])
    rule_matrix: list[list[Decimal]]

    @property
    def num_vars(self) -> int:
        return len(self.first_domain)

    @property
    def num_equations(self) -> int:
        return len(self.second_domain)


@dataclass
class InverseInferenceResult:
    """Результат решения системы нечётких реляционных уравнений."""

    premise_name: str
    first_domain: list[str]
    has_solution: bool
    greatest_solution: tuple[Decimal, ...]
    minimal_solutions: list[tuple[Decimal, ...]]
    solution_boxes: list[SolutionBox]
    raw_combinations_count: int = 0

    def format_answer(self) -> str:
        """Форматирует итоговый ответ в виде объединения множеств {<x_i, [low, high]>, ...}."""
        header = f"Ответ: множество всех решений {self.premise_name}(x) ="
        if not self.has_solution or not self.solution_boxes:
            return f"{header} ∅ (решений не существует)"

        lines = [header]
        for idx, box in enumerate(self.solution_boxes):
            prefix = "    " if idx == 0 else "  ∪ "
            lines.append(f"{prefix}{box.format_as_fuzzy_set(self.first_domain)}")
        return "\n".join(lines)


class CriticalEquation(NamedTuple):
    """Уравнение с B(y_j) > 0 и индексами переменных, на которых достигается B(y_j)."""

    row_idx: int
    degree: Decimal
    var_indices: list[int]
