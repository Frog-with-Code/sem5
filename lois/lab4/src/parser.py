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
from pathlib import Path

from .models import InverseKnowledgeBase


class InverseKnowledgeBaseParser:
    """
    Строгий синтаксический анализатор базы знаний по БНФ:
    <база знаний> ::= <заголовок><таблица следствия><новая строка><таблица правила>
                    | <заголовок><таблица правила><новая строка><таблица следствия>
    """

    # <имя> ::= <буква>|<буква><символы>
    NAME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9]*$")
    # <степень принадлежности> ::= <действительное число с 0 по 1>
    DEGREE_RE = re.compile(r"^(?:0(?:\.[0-9]+)?|1(?:\.0+)?)$")
    # <разделители> ::= <пробел> | <пробел><разделители>
    SEP_RE = re.compile(r" +")

    @classmethod
    def parse_file(cls, filepath: str) -> InverseKnowledgeBase:
        with open(filepath, "r", encoding="utf-8") as file:
            content = file.read()

        return cls.parse_text(content)

    @classmethod
    def parse_text(cls, content: str) -> InverseKnowledgeBase:
        header_lines, block1_lines, block2_lines = cls._split_raw_blocks(content)
        premise_name = cls._parse_header(header_lines)

        table1 = cls._parse_table_block(block1_lines, "блок 1")
        table2 = cls._parse_table_block(block2_lines, "блок 2")

        first_domain, second_domain, consequent_degrees, rule_matrix = (
            cls._resolve_tables_order(table1, table2)
        )

        return InverseKnowledgeBase(
            premise_name=premise_name,
            first_domain=first_domain,
            second_domain=second_domain,
            consequent_degrees=consequent_degrees,
            rule_matrix=rule_matrix,
        )

    @classmethod
    def _split_raw_blocks(cls, content: str) -> tuple[list[str], list[str], list[str]]:
        """Нормализует текст и разбивает его на 3 сырых блока строк."""

        if not content:
            raise ValueError("Файл базы знаний пуст")

        normalized = "\n".join(content.splitlines())

        if "\t" in normalized:
            raise ValueError(
                "Обнаружен символ табуляции. По БНФ разделителем может быть только пробел."
            )

        raw_blocks = normalized.split("\n\n")
        if len(raw_blocks) != 3:
            raise ValueError(
                f"Нарушение структуры БНФ: ожидается 3 блока "
                f"(заголовок, таблица следствия, таблица правила), "
                f"разделённых ровно одной пустой строкой. Получено блоков: {len(raw_blocks)}."
            )

        return (
            raw_blocks[0].split("\n"),
            raw_blocks[1].split("\n"),
            raw_blocks[2].split("\n"),
        )

    @classmethod
    def _parse_header(cls, header_lines: list[str]) -> str:
        """Проверяет и извлекает имя предиката посылки из блока заголовка."""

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

        return premise_name

    @classmethod
    def _resolve_tables_order(
        cls,
        table1: tuple[list[str], list[list[Decimal]]],
        table2: tuple[list[str], list[list[Decimal]]],
    ) -> tuple[list[str], list[str], list[Decimal], list[list[Decimal]]]:
        """Определяет, какая таблица является следствием, а какая — правилом."""

        table1_header, table1_rows = table1
        table2_header, table2_rows = table2

        consequent_first = cls._can_be_consequent(
            table1_header, table1_rows, table2_header, table2_rows
        )
        rule_first = cls._can_be_consequent(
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

        # Если возможны оба варианта (случай матриц 1x1), выбираем первый вариант из БНФ
        if consequent_first:
            return table2_header, table1_header, table1_rows[0], table2_rows

        return table1_header, table2_header, table2_rows[0], table1_rows

    @classmethod
    def _parse_table_block(
        cls, lines: list[str], block_label: str
    ) -> tuple[list[str], list[list[Decimal]]]:
        if len(lines) < 2:
            raise ValueError(
                f"Ошибка в '{block_label}': таблица должна содержать строку элементов домена "
                f"и как минимум одну строку степеней принадлежности."
            )

        domain_elements = cls._parse_domain_header(lines[0], block_label)
        expected_cols = len(domain_elements)

        rows = [
            cls._parse_degree_row(
                row_line, expected_cols, f"{block_label}, строка чисел №{row_idx}"
            )
            for row_idx, row_line in enumerate(lines[1:], start=1)
        ]

        return domain_elements, rows

    @classmethod
    def _parse_domain_header(cls, header_line: str, block_label: str) -> list[str]:
        """Проверяет и извлекает список уникальных элементов домена из первой строки таблицы."""

        cls._validate_no_edge_spaces(header_line, f"{block_label}, строка заголовка")
        domain_elements = cls.SEP_RE.split(header_line)

        seen: set[str] = set()
        for elem in domain_elements:
            if not cls.NAME_RE.match(elem):
                raise ValueError(
                    f"Ошибка в '{block_label}': некорректное имя элемента домена '{elem}'"
                )
            if elem in seen:
                raise ValueError(
                    f"Ошибка в '{block_label}': дублирующийся элемент домена '{elem}'"
                )
            seen.add(elem)

        return domain_elements

    @classmethod
    def _parse_degree_row(
        cls, row_line: str, expected_cols: int, row_context: str
    ) -> list[Decimal]:
        """Проверяет и преобразует одну строку степеней принадлежности в список Decimal."""

        cls._validate_no_edge_spaces(row_line, row_context)
        tokens = cls.SEP_RE.split(row_line)

        if len(tokens) != expected_cols:
            raise ValueError(
                f"Ошибка в '{row_context}': "
                f"ожидалось {expected_cols} значений (по числу элементов в заголовке), "
                f"получено {len(tokens)}."
            )

        parsed_row: list[Decimal] = []
        for token in tokens:
            if not cls.DEGREE_RE.match(token):
                raise ValueError(
                    f"Ошибка в '{row_context}': "
                    f"некорректная степень принадлежности '{token}'. "
                    f"Ожидается число от 0 до 1 по БНФ (например: 0, 0.5, 1, 1.0)."
                )
            parsed_row.append(Decimal(token))

        return parsed_row

    @staticmethod
    def _can_be_consequent(
        cons_header: list[str],
        cons_rows: list[list[Decimal]],
        rule_header: list[str],
        rule_rows: list[list[Decimal]],
    ) -> bool:
        if len(cons_rows) != 1 or len(cons_rows[0]) != len(cons_header):
            return False

        m = len(cons_header)
        n = len(rule_header)
        if len(rule_rows) != m:
            return False

        return all(len(row) == n for row in rule_rows)

    @staticmethod
    def _validate_no_edge_spaces(line: str, context: str) -> None:
        if not line:
            raise ValueError(f"Пустая строка в недопустимом месте ({context})")

        if line != line.strip(" "):
            raise ValueError(
                f"Обнаружены ведущие или завершающие пробелы ({context}): '{line}'"
            )


def resolve_kb_path(user_input: str) -> str:
    """
    Поиск файла базы знаний:
    1. Очищает от кавычек и крайних пробелов.
    2. Проверяет относительно текущей директории терминала (CWD).
    3. Проверяет относительно директории модуля parser.py.
    4. Проверяет относительно родительской директории проекта.
    """

    clean_path = user_input.strip("\"' ")
    p = Path(clean_path)

    if p.exists():
        return str(p.resolve())

    script_dir = Path(__file__).resolve().parent
    if (script_dir / clean_path).exists():
        return str((script_dir / clean_path).resolve())

    if (script_dir.parent / clean_path).exists():
        return str((script_dir.parent / clean_path).resolve())

    return clean_path
