#########################################################################################################################################
# Индивидуальная практическая работа 2 по дисциплине ЛОИС
# Выполнена студентами группы 421702 БГУИР Шумиловым Артемом Андреевичем, Пушистовой Екатериной Сергеевной, Ященко Александрой Вадимовной
# Модуль тестирования парсера и алгоритма обратного нечёткого вывода (Вариант 1)
# Версия 1.1 от 03.12.2026
#
# Практикум по логическим основам интеллектуальных систем / В. В. Голенков и др. — Минск: БГУИР, 2011.
#########################################################################################################################################

import unittest
from decimal import Decimal

from ..inference import InverseFuzzyInferenceEngine
from ..operations import max_min_composition
from ..parser import InverseKnowledgeBaseParser


class TestInverseFuzzyInference(unittest.TestCase):
    def _assert_all_endpoints_valid(self, kb, result):
        """Проверяет, что граничные точки каждого интервального блока удовлетворяют системе."""
        for box in result.solution_boxes:
            lower_vec = [iv.lower for iv in box.intervals]
            upper_vec = [iv.upper for iv in box.intervals]
            self.assertEqual(
                max_min_composition(kb.rule_matrix, lower_vec), kb.consequent_degrees
            )
            self.assertEqual(
                max_min_composition(kb.rule_matrix, upper_vec), kb.consequent_degrees
            )

    def test_both_table_orders_produce_identical_result(self):
        text_cons_first = "A\n\ny1 y2\n0.5 0.3\n\nx1 x2 x3\n0.8 0.4 0.5\n0.2 0.7 0.3\n"
        text_rule_first = "A\n\nx1 x2 x3\n0.8 0.4 0.5\n0.2 0.7 0.3\n\ny1 y2\n0.5 0.3\n"
        kb1 = InverseKnowledgeBaseParser.parse_text(text_cons_first)
        kb2 = InverseKnowledgeBaseParser.parse_text(text_rule_first)

        res1 = InverseFuzzyInferenceEngine(kb1).solve(verbose=False)
        res2 = InverseFuzzyInferenceEngine(kb2).solve(verbose=False)

        self.assertTrue(res1.has_solution)
        self.assertEqual(
            res1.greatest_solution, (Decimal("0.5"), Decimal("0.3"), Decimal(1))
        )
        self.assertEqual(res1.raw_combinations_count, 4)
        self.assertEqual(len(res1.solution_boxes), 3)
        self.assertEqual(res1.solution_boxes, res2.solution_boxes)
        self._assert_all_endpoints_valid(kb1, res1)

    def test_no_solution(self):
        text = "P\n\ny1 y2\n0.8 0.2\n\nx1 x2\n0.9 0.5\n0.7 0.1\n"
        kb = InverseKnowledgeBaseParser.parse_text(text)
        res = InverseFuzzyInferenceEngine(kb).solve(verbose=False)
        self.assertFalse(res.has_solution)
        self.assertEqual(res.solution_boxes, [])
        self.assertIn("∅", res.format_answer())

    def test_zero_consequent(self):
        text = "P\n\ny1 y2\n0 0\n\nx1 x2\n0.5 0\n0 0\n"
        kb = InverseKnowledgeBaseParser.parse_text(text)
        res = InverseFuzzyInferenceEngine(kb).solve(verbose=False)
        self.assertTrue(res.has_solution)
        self.assertEqual(res.greatest_solution, (Decimal(0), Decimal(1)))
        self.assertEqual(res.minimal_solutions, [(Decimal(0), Decimal(0))])
        self._assert_all_endpoints_valid(kb, res)

    def test_minimal_two_variable_non_cartesian(self):
        text = "A\n\ny1\n0.5\n\nx1 x2\n0.8 0.8\n"
        kb = InverseKnowledgeBaseParser.parse_text(text)
        res = InverseFuzzyInferenceEngine(kb).solve(verbose=False)
        self.assertTrue(res.has_solution)
        self.assertEqual(len(res.solution_boxes), 2)
        expected_answer = (
            "Ответ: множество всех решений A(x) =\n"
            "    {<x1, [0.0000, 0.5000]>, <x2, [0.5000, 0.5000]>}\n"
            "  ∪ {<x1, [0.5000, 0.5000]>, <x2, [0.0000, 0.5000]>}"
        )
        self.assertEqual(res.format_answer(), expected_answer)
        self._assert_all_endpoints_valid(kb, res)

    def test_bnf_rejects_invalid_degree_and_tabs(self):
        bad_degree = "A\n\ny1\n1.2\n\nx1\n0.5\n"
        with self.assertRaises(ValueError):
            InverseKnowledgeBaseParser.parse_text(bad_degree)

        with_tab = "A\n\ny1\n0.5\n\nx1\tx2\n0.5 0.5\n"
        with self.assertRaises(ValueError):
            InverseKnowledgeBaseParser.parse_text(with_tab)


if __name__ == "__main__":
    unittest.main()
