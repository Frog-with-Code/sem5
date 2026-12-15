#########################################################################################################################################
# Индивидуальная практическая работа 2 по дисциплине ЛОИС
# Выполнена студентами группы 421702 БГУИР Шумиловым Артемом Андреевичем, Пушистовой Екатериной Сергеевной, Ященко Александрой Вадимовной
# Главный файл программы (точка входа для обратного нечёткого логического вывода)
# Версия 1.0 от 03.12.2026
#
# Практикум по логическим основам интеллектуальных систем / В. В. Голенков и др. — Минск: БГУИР, 2011.
#########################################################################################################################################

from .inference import InverseFuzzyInferenceEngine
from .parser import InverseKnowledgeBaseParser, resolve_kb_path


def main() -> None:
    print("======================================================================")
    print("  ЛОИС. Лабораторная работа №4. Обратный нечёткий вывод (Вариант 1)")
    print("======================================================================")

    filepath = input(
        "Введите имя файла базы знаний (по умолчанию 'kb/kb_example1.txt'): "
    ).strip()
    if not filepath:
        filepath = "kb/kb_example1.txt"

    try:
        resolved_path = resolve_kb_path(filepath)
        kb = InverseKnowledgeBaseParser.parse_file(resolved_path)
    except OSError as os_e:
        print(f"[Ошибка загрузки базы знаний]: {os_e.strerror} ({os_e.filename})")
        return
    except ValueError as val_e:
        print(f"\n[Ошибка синтаксического анализа базы знаний]: {val_e}")
        return

    engine = InverseFuzzyInferenceEngine(kb)
    result = engine.solve()
    engine.print_solution(result)


if __name__ == "__main__":
    main()
