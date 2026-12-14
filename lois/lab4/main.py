#########################################################################################################################################
# Индивидуальная практическая работа 2 по дисциплине ЛОИС
# Выполнена студентами группы 421702 БГУИР Шумиловым Артемом Андреевичем, Пушистовой Екатериной Сергеевной, Ященко Александрой Вадимовной
# Главный файл программы (точка входа для обратного нечёткого логического вывода)
# Версия 1.0 от 03.12.2026
#
# Практикум по логическим основам интеллектуальных систем / В. В. Голенков и др. — Минск: БГУИР, 2011.
#########################################################################################################################################

from pathlib import Path

from .inference import InverseFuzzyInferenceEngine
from .parser import InverseKnowledgeBaseParser


def resolve_kb_path(user_input: str) -> str:
    """
    Поиск файла базы знаний:
    1. Очищает от кавычек и крайних пробелов.
    2. Проверяет относительно текущей директории терминала (CWD).
    3. Проверяет относительно директории модуля main.py.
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


def main() -> None:
    print("======================================================================")
    print("  ЛОИС. Лабораторная работа №4. Обратный нечёткий вывод (Вариант 1)")
    print("======================================================================")

    filename = input(
        "Введите имя файла базы знаний (по умолчанию 'kb/kb_example1.txt'): "
    ).strip()
    if not filename:
        filename = "kb/kb_example1.txt"

    resolved_path = resolve_kb_path(filename)

    try:
        kb = InverseKnowledgeBaseParser.parse_file(resolved_path)
    except ValueError as exc:
        print(f"\n[Ошибка синтаксического анализа базы знаний]: {exc}")
        return

    engine = InverseFuzzyInferenceEngine(kb)
    result = engine.solve()
    engine.print_solution(result)


if __name__ == "__main__":
    main()
