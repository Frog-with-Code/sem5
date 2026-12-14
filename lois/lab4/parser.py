#########################################################################################################################################
# Индивидуальная практическая работа 2 по дисциплине ЛОИС
# Выполнена студентами группы 421702 БГУИР Шумиловым Артемом Андреевичем, Пушистовой Екатериной Сергеевной, Ященко Александрой Вадимовной
# Модуль синтаксического анализа базы знаний обратного вывода по БНФ-грамматике
# Версия 1.0 от 03.12.2026
#
# Практикум по логическим основам интеллектуальных систем / В. В. Голенков и др. — Минск: БГУИР, 2011.
#########################################################################################################################################

import re
from decimal import Decimal

from .models import InverseKnowledgeBase


class InverseKnowledgeBaseParser:
    """
    Строгий синтаксический анализатор базы знаний по БНФ:
    <база знаний> ::= <заголовок><таблица следствия><новая строка><таблица правила>
                    | <заголовок><таблица правила><новая строка><таблица следствия>
    """

    # <имя> ::= <буква>|<буква><символы>
    NAME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9]*$")
    # <действительное число с 0 по 1> ::= 1 | 1.0+ | 0 | 0.[0-9]+
    DEGREE_RE = re.compile(r"^(?:0(?:\.[0-9]+)?|1(?:\.0+)?)$")
    # <разделители> ::= <пробел> | <пробел><разделители>
    SEP_RE = re.compile(r" +")

    @classmethod
    def parse_file(cls, filepath: str) -> InverseKnowledgeBase:
        try:
            with open(filepath, "r", encoding="utf-8") as file:
                content = file.read()
        except OSError as exc:
            raise ValueError(f"Не удалось открыть файл '{filepath}': {exc}") from exc

        return cls.parse_text(content)

    @classmethod
    def parse_text(cls, content: str) -> InverseKnowledgeBase:
        if not content:
            raise ValueError("Файл базы знаний пуст.")

        # Приводим переводы строк к единому виду
        normalized = content.replace("\r\n", "\n").replace("\r", "\n")

        # В грамматике последний блок завершается <новая строка>;
        # убираем один завершающий перевод строки, если он присутствует
        normalized = normalized.removesuffix("\n")

        if "\t" in normalized:
            raise ValueError(
                "Обнаружен символ табуляции. По БНФ разделителем может быть только пробел."
            )

        raw_blocks = normalized.split("\n\n")
        if len(raw_blocks) != 3:
            raise ValueError(
                f"Нарушение структуры БНФ: ожидается 3 блока "
                f"(<заголовок>, <таблица следствия>, <таблица правила>), "
                f"разделённых ровно одной пустой строкой; получено блоков: {len(raw_blocks)}."
            )

        header_lines = raw_blocks[0].split("\n")
        block1_lines = raw_blocks[1].split("\n")
        block2_lines = raw_blocks[2].split("\n")

        # 1. Разбор <заголовок>
        if len(header_lines) != 1:
            raise ValueError(
                "Некорректный заголовок: ожидается ровно одна строка с именем предиката посылки."
            )
        premise_name = header_lines[0]
        cls._validate_no_edge_spaces(premise_name, "заголовок")
        if not cls.NAME_RE.match(premise_name):
            raise ValueError(
                f"Некорректное имя предиката посылки '{premise_name}'. "
                f"Ожидается латинская буква, за которой могут следовать латинские буквы и цифры."
            )

        # 2. Разбор двух табличных блоков
        table1_header, table1_rows = cls._parse_table_block(block1_lines, "блок 1")
        table2_header, table2_rows = cls._parse_table_block(block2_lines, "блок 2")

        # 3. Определение порядка (<следствие> -> <правило> или <правило> -> <следствие>)
        consequent_first = cls._can_be_consequent_then_rule(
            table1_header, table1_rows, table2_header, table2_rows
        )
        rule_first = cls._can_be_consequent_then_rule(
            table2_header, table2_rows, table1_header, table1_rows
        )

        if not consequent_first and not rule_first:
            raise ValueError(
                "Несоответствие размерностей таблиц следствия и правила: "
                f"блок 1 ({len(table1_header)} столбцов, {len(table1_rows)} строк), "
                f"блок 2 ({len(table2_header)} столбцов, {len(table2_rows)} строк). "
                "Количество строк матрицы правила должно совпадать с числом элементов второго домена, "
                "а у таблицы следствия должна быть ровно одна строка степеней истинности."
            )

        # Если возможны оба варианта (случай матриц 1x1), выбираем первый вариант из БНФ:
        # <заголовок><таблица следствия><новая строка><таблица правила>
        if consequent_first:
            second_domain = table1_header
            consequent_degrees = table1_rows[0]
            first_domain = table2_header
            rule_matrix = table2_rows
        else:
            first_domain = table1_header
            rule_matrix = table1_rows
            second_domain = table2_header
            consequent_degrees = table2_rows[0]

        return InverseKnowledgeBase(
            premise_name=premise_name,
            first_domain=first_domain,
            second_domain=second_domain,
            consequent_degrees=consequent_degrees,
            rule_matrix=rule_matrix,
        )

    @classmethod
    def _parse_table_block(
        cls, lines: list[str], block_label: str
    ) -> tuple[list[str], list[list[Decimal]]]:
        if len(lines) < 2:
            raise ValueError(
                f"Ошибка в '{block_label}': таблица должна содержать строку элементов домена "
                f"и как минимум одну строку степеней принадлежности."
            )

        header_line = lines[0]
        cls._validate_no_edge_spaces(header_line, f"{block_label}, строка заголовка")
        domain_elements = cls.SEP_RE.split(header_line)

        seen: set[str] = set()
        for elem in domain_elements:
            if not cls.NAME_RE.match(elem):
                raise ValueError(
                    f"Ошибка в '{block_label}': некорректное имя элемента домена '{elem}'."
                )
            if elem in seen:
                raise ValueError(
                    f"Ошибка в '{block_label}': дублирующийся элемент домена '{elem}'."
                )
            seen.add(elem)

        expected_cols = len(domain_elements)
        rows: list[list[Decimal]] = []

        for row_idx, row_line in enumerate(lines[1:], start=1):
            cls._validate_no_edge_spaces(
                row_line, f"{block_label}, строка чисел №{row_idx}"
            )
            tokens = cls.SEP_RE.split(row_line)

            if len(tokens) != expected_cols:
                raise ValueError(
                    f"Ошибка в '{block_label}', строка чисел №{row_idx}: "
                    f"ожидалось {expected_cols} значений (по числу элементов в заголовке), "
                    f"получено {len(tokens)}."
                )

            parsed_row: list[Decimal] = []
            for token in tokens:
                if not cls.DEGREE_RE.match(token):
                    raise ValueError(
                        f"Ошибка в '{block_label}', строка чисел №{row_idx}: "
                        f"некорректная степень принадлежности '{token}'. "
                        f"Ожидается число от 0 до 1 по БНФ (например: 0, 0.5, 1, 1.0)."
                    )
                parsed_row.append(Decimal(token))
            rows.append(parsed_row)

        return domain_elements, rows

    @staticmethod
    def _can_be_consequent_then_rule(
        cons_header: list[str],
        cons_rows: list[list[Decimal]],
        rule_header: list[str],
        rule_rows: list[list[Decimal]],
    ) -> bool:
        # Таблица следствия: ровно 1 строка значений длины m
        if len(cons_rows) != 1 or len(cons_rows[0]) != len(cons_header):
            return False
        m = len(cons_header)
        n = len(rule_header)
        # Таблица правила: ровно m строк, каждая длины n
        if len(rule_rows) != m:
            return False
        return all(len(row) == n for row in rule_rows)

    @staticmethod
    def _validate_no_edge_spaces(line: str, context: str) -> None:
        if not line:
            raise ValueError(f"Пустая строка в недопустимом месте ({context}).")
        if line != line.strip(" "):
            raise ValueError(
                f"Обнаружены ведущие или завершающие пробелы ({context}): '{line}'."
            )
