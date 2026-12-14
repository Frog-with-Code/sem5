#########################################################################################################################################
# Индивидуальная практическая работа 2 по дисциплине ЛОИС
# Выполнена студентами группы 421702 БГУИР Шумиловым Артемом Андреевичем, Пушистовой Екатериной Сергеевной, Ященко Александрой Вадимовной
# Модуль алгоритма обратного нечёткого логического вывода (Вариант 1: max-min композиция, импликация Гёделя)
# Версия 1.2 от 14.12.2026 (упрощена структура методов для построения блок-схем, убрана дублирующая проверка совместности)
#
# Практикум по логическим основам интеллектуальных систем / В. В. Голенков и др. — Минск: БГУИР, 2011.
# Sanchez E. Resolution of composite fuzzy relation equations // Information and Control. 1976. Vol. 30. P. 38–48.
#########################################################################################################################################

import math
from decimal import Decimal

from .models import (
    CriticalEquation,
    Interval,
    InverseInferenceResult,
    InverseKnowledgeBase,
    SolutionBox,
    format_decimal,
)
from .operations import (
    ONE,
    ZERO,
    godel_implication,
    max_min_composition_row,
    t_norm_min,
)


class InverseFuzzyInferenceEngine:
    """
    Движок обратного нечёткого логического вывода (Вариант 1) для системы уравнений:
        max_i min(R(x_i, y_j), A(x_i)) = B(y_j),   j = 1..m.
    """

    def __init__(self, kb: InverseKnowledgeBase):
        self.kb = kb

    @property
    def _hat_name(self) -> str:
        """Обозначение наибольшего решения: Â для однобуквенного имени или Name^ для длинного."""
        if len(self.kb.premise_name) == 1:
            return f"{self.kb.premise_name}\u0302"
        return f"{self.kb.premise_name}^"

    def solve(self, verbose: bool = True) -> InverseInferenceResult:
        """Основной сценарий обратного нечёткого логического вывода (Шаги 1–4)."""
        if verbose:
            self._print_input_and_system()

        # Шаг 1: вычисление наибольшего потенциального решения Â(x)
        greatest = self._compute_greatest_solution()
        if verbose:
            self._print_step1_greatest(greatest)

        # Шаг 2: подстановка Â в систему и проверка совместности (теорема Санчеса)
        substituted = [
            max_min_composition_row(row, greatest) for row in self.kb.rule_matrix
        ]
        if verbose:
            self._print_step2_substitution(greatest, substituted)

        if substituted != self.kb.consequent_degrees:
            result = self._build_result(greatest=greatest, has_solution=False)
            if verbose:
                self._print_step4_result(result)
            return result

        # Шаг 3: поиск критических переменных для уравнений с B(y_j) > 0
        critical_eqs = self._form_critical_equations(greatest)
        if verbose:
            self._print_step3_critical(critical_eqs)

        # Шаг 4: поиск всех Парето-минимальных нижних границ и формирование интервалов
        raw_combinations = math.prod(len(eq.var_indices) for eq in critical_eqs)
        minimal_solutions = self._find_minimal_solutions(critical_eqs)
        boxes = self._build_solution_boxes(minimal_solutions, greatest)

        result = self._build_result(
            greatest=greatest,
            has_solution=True,
            minimal_solutions=minimal_solutions,
            boxes=boxes,
            raw_combinations=raw_combinations,
        )
        if verbose:
            self._print_step4_result(result)

        return result

    def _build_result(
        self,
        greatest: tuple[Decimal, ...],
        has_solution: bool,
        minimal_solutions: list[tuple[Decimal, ...]] | None = None,
        boxes: list[SolutionBox] | None = None,
        raw_combinations: int = 0,
    ) -> InverseInferenceResult:
        return InverseInferenceResult(
            premise_name=self.kb.premise_name,
            first_domain=self.kb.first_domain,
            has_solution=has_solution,
            greatest_solution=greatest,
            minimal_solutions=minimal_solutions or [],
            solution_boxes=boxes or [],
            raw_combinations_count=raw_combinations,
        )

    def _compute_greatest_solution(self) -> tuple[Decimal, ...]:
        """Вычисляет наибольшее потенциальное решение: Â(x_i) = min_j I_G(R(x_i, y_j), B(y_j))."""
        upper_bounds: list[Decimal] = []
        for i in range(self.kb.num_vars):
            bound = ONE
            for j in range(self.kb.num_equations):
                imp_val = godel_implication(
                    self.kb.rule_matrix[j][i], self.kb.consequent_degrees[j]
                )
                bound = min(bound, imp_val)
            upper_bounds.append(bound)
        return tuple(upper_bounds)

    def _form_critical_equations(
        self, greatest: tuple[Decimal, ...]
    ) -> list[CriticalEquation]:
        """Для каждого уравнения с B(y_j) > 0 находит индексы переменных с min(R, Â) = B(y_j)."""
        critical_eqs: list[CriticalEquation] = []
        for j, b_j in enumerate(self.kb.consequent_degrees):
            if b_j == ZERO:
                continue

            indices = [
                i
                for i in range(self.kb.num_vars)
                if t_norm_min(self.kb.rule_matrix[j][i], greatest[i]) == b_j
            ]
            critical_eqs.append(CriticalEquation(j, b_j, indices))

        return critical_eqs

    def _find_minimal_solutions(
        self, critical_eqs: list[CriticalEquation]
    ) -> list[tuple[Decimal, ...]]:
        """Находит все Парето-минимальные наборы нижних границ (без дубликатов и поглощений)."""
        ordered_eqs = sorted(
            critical_eqs,
            key=lambda eq: (-eq.degree, len(eq.var_indices), eq.row_idx),
        )
        minimal_solutions: list[tuple[Decimal, ...]] = []
        current_lower = [ZERO] * self.kb.num_vars

        self._backtrack_minimal_solutions(
            eq_idx=0,
            ordered_eqs=ordered_eqs,
            current_lower=current_lower,
            minimal_solutions=minimal_solutions,
        )
        minimal_solutions.sort()
        return minimal_solutions

    def _backtrack_minimal_solutions(
        self,
        eq_idx: int,
        ordered_eqs: list[CriticalEquation],
        current_lower: list[Decimal],
        minimal_solutions: list[tuple[Decimal, ...]],
    ) -> None:
        """Рекурсивный перебор с отсечением поглощаемых ветвей."""
        if any(self._is_dominated_by(current_lower, sol) for sol in minimal_solutions):
            return

        if eq_idx == len(ordered_eqs):
            candidate = tuple(current_lower)
            minimal_solutions[:] = [
                sol
                for sol in minimal_solutions
                if not self._is_dominated_by(sol, candidate)
            ]
            minimal_solutions.append(candidate)
            return

        eq = ordered_eqs[eq_idx]
        if any(current_lower[i] >= eq.degree for i in eq.var_indices):
            self._backtrack_minimal_solutions(
                eq_idx + 1, ordered_eqs, current_lower, minimal_solutions
            )
            return

        for var_idx in eq.var_indices:
            prev_val = current_lower[var_idx]
            current_lower[var_idx] = eq.degree
            self._backtrack_minimal_solutions(
                eq_idx + 1, ordered_eqs, current_lower, minimal_solutions
            )
            current_lower[var_idx] = prev_val

    @staticmethod
    def _is_dominated_by(
        vec_a: list[Decimal] | tuple[Decimal, ...],
        vec_b: tuple[Decimal, ...],
    ) -> bool:
        """Возвращает True, если vec_b <= vec_a покомпонентно (vec_a поглощается vec_b)."""
        return all(b <= a for a, b in zip(vec_a, vec_b))

    @staticmethod
    def _build_solution_boxes(
        minimal_solutions: list[tuple[Decimal, ...]],
        greatest: tuple[Decimal, ...],
    ) -> list[SolutionBox]:
        """Преобразует пары (нижняя граница, верхняя граница) в интервальные блоки решений."""
        return [
            SolutionBox(
                tuple(
                    Interval(lower=low_i, upper=up_i)
                    for low_i, up_i in zip(min_sol, greatest)
                )
            )
            for min_sol in minimal_solutions
        ]

    def _print_input_and_system(self) -> None:
        print("\nИсходные данные")
        cons_pairs = ", ".join(
            f"<{y}, {format_decimal(b)}>"
            for y, b in zip(self.kb.second_domain, self.kb.consequent_degrees)
        )
        print(f"Следствие B(y) = {{{cons_pairs}}}")

        print("Правило R(x, y) (строки - y, столбцы - x):")
        header = " " * 10 + "".join(f"{x:>10}" for x in self.kb.first_domain)
        print(header)
        for y, row in zip(self.kb.second_domain, self.kb.rule_matrix):
            row_str = f"{y:>10}" + "".join(f"{format_decimal(val):>10}" for val in row)
            print(row_str)

        print("\nСистема уравнений (max-min композиция):")
        for row, b_j in zip(self.kb.rule_matrix, self.kb.consequent_degrees):
            terms = ", ".join(
                f"min({format_decimal(r)}, {self.kb.premise_name}({x}))"
                for r, x in zip(row, self.kb.first_domain)
            )
            print(f"  max({terms}) = {format_decimal(b_j)}")

    def _print_step1_greatest(self, greatest: tuple[Decimal, ...]) -> None:
        hat = self._hat_name
        print(
            f"\nШаг 1. Наибольшее решение {hat}(x) = min по y I_G(R(x,y), B(y)), "
            f"I_G(a,b) = 1 при a <= b, иначе b"
        )
        for i, x in enumerate(self.kb.first_domain):
            terms = [
                f"I_G({format_decimal(row[i])}, {format_decimal(b_j)})="
                f"{format_decimal(godel_implication(row[i], b_j))}"
                for row, b_j in zip(self.kb.rule_matrix, self.kb.consequent_degrees)
            ]
            print(
                f"  {hat}({x}) = min({', '.join(terms)}) = {format_decimal(greatest[i])}"
            )

    def _print_step2_substitution(
        self, greatest: tuple[Decimal, ...], substituted: list[Decimal]
    ) -> None:
        hat = self._hat_name
        print(f"\nШаг 2. Подстановка {hat} в систему")
        for y, row, b_j, res_j in zip(
            self.kb.second_domain,
            self.kb.rule_matrix,
            self.kb.consequent_degrees,
            substituted,
        ):
            terms = [
                f"min({format_decimal(r_ji)}, {format_decimal(x_hat_i)})="
                f"{format_decimal(t_norm_min(r_ji, x_hat_i))}"
                for r_ji, x_hat_i in zip(row, greatest)
            ]
            cmp_sign = "=" if res_j == b_j else "!="
            print(
                f"  {y}: max({', '.join(terms)}) = {format_decimal(res_j)} "
                f"{cmp_sign} B({y}) = {format_decimal(b_j)}"
            )

    def _print_step3_critical(self, critical_eqs: list[CriticalEquation]) -> None:
        hat = self._hat_name
        print(
            f"\nШаг 3. Элементы x, на которых достигается B(y) "
            f"(min(R(x,y), {hat}(x)) = B(y)):"
        )
        crit_by_row = {eq.row_idx: eq.var_indices for eq in critical_eqs}
        for j, (y, b_j) in enumerate(
            zip(self.kb.second_domain, self.kb.consequent_degrees)
        ):
            if b_j == ZERO:
                print(f"  {y}: любое (B({y}) = 0.0000)")
            else:
                elements = ", ".join(self.kb.first_domain[i] for i in crit_by_row[j])
                print(f"  {y}: {{{elements}}}")

    @staticmethod
    def _print_step4_result(result: InverseInferenceResult) -> None:
        if result.has_solution:
            print(
                f"\nШаг 4. Найдено наборов нижних границ: {result.raw_combinations_count}, "
                f"после исключения поглощённых: {len(result.solution_boxes)}\n"
            )
        else:
            print()
        print(result.format_answer())
