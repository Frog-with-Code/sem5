from __future__ import annotations
import os

from typing import Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QComboBox,
    QDialog,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QPushButton,
    QRadioButton,
    QSpinBox,
    QStackedWidget,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from sovenok.data.models import (
    Course,
    LearningDirection,
    Lesson,
    Methodologist,
    Task,
)
from sovenok.logic.services import ContentCatalog, ContentEditor
from sovenok.ui.styles import (
    ADULT_STYLE,
    AudioPlayer,
    clear_layout,
    render_media_on_label,
)


class LessonRemarksDialog(QDialog):
    """Модальное окно «Замечания к занятию» (Рисунок 32)."""

    def __init__(self, remarks: list[str], parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("🦉 Совёнок — Замечания к занятию")
        self.setFixedSize(480, 300)
        self.setStyleSheet(ADULT_STYLE)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)

        title = QLabel("🦉 Занятие не опубликовано")
        title.setStyleSheet("font-size: 20px; font-weight: 700; color: #b45309;")
        layout.addWidget(title)

        subtitle = QLabel("Проверка комплектности нашла замечания:")
        subtitle.setStyleSheet("color: #6b7280;")
        layout.addWidget(subtitle)

        for remark in remarks:
            item_label = QLabel(f"- {remark}")
            item_label.setWordWrap(True)
            item_label.setStyleSheet("font-size: 14px;")
            layout.addWidget(item_label)

        layout.addStretch()

        fix_btn = QPushButton("Исправить")
        fix_btn.setProperty("kind", "primary")
        fix_btn.clicked.connect(self.accept)
        layout.addWidget(fix_btn, alignment=Qt.AlignmentFlag.AlignRight)


class MethodologistInterface(QMainWindow):
    """UML: ИнтерфейсМетодиста <<UI>> (Рисунки 28–32, 36)."""

    returned_to_children = Signal()

    def __init__(self, editor: ContentEditor, catalog: ContentCatalog) -> None:
        super().__init__()
        self._editor = editor
        self._catalog = catalog

        self._current_methodologist: Optional[Methodologist] = None
        self._current_lesson: Optional[Lesson] = None
        self._current_task: Optional[Task] = None
        self._preview_tasks: list[Task] = []
        self._preview_index: int = 0
        self._selected_methodologist_id: int = 1
        self._methodologist_buttons: dict[int, QPushButton] = {}
        self._switching_window: bool = False

        self._audio_player = AudioPlayer()
        self._preview_audio_path: str = ""

        self.setWindowTitle("🦉 Совёнок — Рабочее место педагога-методиста")
        self.resize(1060, 700)

        root = QWidget()
        root.setObjectName("AdultRoot")
        root.setStyleSheet(ADULT_STYLE)
        self.setCentralWidget(root)

        main_layout = QVBoxLayout(root)
        main_layout.setContentsMargins(0, 0, 0, 0)

        self._stack = QStackedWidget()
        main_layout.addWidget(self._stack)

        self._select_methodologist_screen = self._build_select_methodologist_screen()
        self._courses_screen = self._build_courses_screen()
        self._editor_screen = self._build_editor_screen()
        self._preview_screen = self._build_preview_screen()

        for screen in (
            self._select_methodologist_screen,
            self._courses_screen,
            self._editor_screen,
            self._preview_screen,
        ):
            self._stack.addWidget(screen)

    def _build_header(self, title_text: str, right_widget: QWidget) -> QFrame:
        header = QFrame()
        header.setObjectName("Header")
        layout = QHBoxLayout(header)
        layout.setContentsMargins(24, 14, 24, 14)

        title = QLabel(title_text)
        title.setStyleSheet("font-size: 20px; font-weight: 700;")
        layout.addWidget(title)
        layout.addStretch()
        layout.addWidget(right_widget)
        return header

    # ---- Экран 1: Выбор методиста (Рисунок 28) ----

    def _build_select_methodologist_screen(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)

        to_children_btn = QPushButton("К детям")
        to_children_btn.clicked.connect(self._on_return_to_children)
        layout.addWidget(
            self._build_header("🦉 Рабочее место педагога-методиста", to_children_btn)
        )

        center = QVBoxLayout()
        center.setAlignment(Qt.AlignmentFlag.AlignCenter)

        card = QFrame()
        card.setProperty("card", True)
        card.setFixedWidth(480)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(28, 28, 28, 28)
        card_layout.setSpacing(12)

        title = QLabel("Кто работает с содержимым?")
        title.setStyleSheet("font-size: 20px; font-weight: 700;")
        card_layout.addWidget(title)

        self._methodologist_list_layout = QVBoxLayout()
        self._methodologist_list_layout.setSpacing(8)
        card_layout.addLayout(self._methodologist_list_layout)

        enter_btn = QPushButton("Войти")
        enter_btn.setProperty("kind", "primary")
        enter_btn.clicked.connect(
            lambda: self.select_methodologist(self._selected_methodologist_id)
        )
        card_layout.addSpacing(8)
        card_layout.addWidget(enter_btn, alignment=Qt.AlignmentFlag.AlignLeft)

        center.addWidget(card)
        layout.addLayout(center, stretch=1)
        return page

    # ---- Экран 2: Курсы и занятия (Рисунок 29) ----

    def _build_courses_screen(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)

        right_box = QWidget()
        right_layout = QHBoxLayout(right_box)
        right_layout.setContentsMargins(0, 0, 0, 0)
        self._methodologist_name_label = QLabel("")
        self._methodologist_name_label.setStyleSheet("color: #6b7280;")
        logout_btn = QPushButton("Выйти")
        logout_btn.clicked.connect(self._on_return_to_children)
        right_layout.addWidget(self._methodologist_name_label)
        right_layout.addWidget(logout_btn)

        layout.addWidget(self._build_header("🦉 Курсы и занятия", right_box))

        body = QHBoxLayout()
        body.setContentsMargins(24, 20, 24, 20)
        body.setSpacing(20)

        left_card = QFrame()
        left_card.setProperty("card", True)
        left_layout = QVBoxLayout(left_card)
        left_layout.setContentsMargins(16, 16, 16, 16)
        left_layout.setSpacing(10)

        left_title = QLabel("Мои курсы")
        left_title.setStyleSheet("font-size: 16px; font-weight: 700;")
        left_layout.addWidget(left_title)

        self._courses_tree = QTreeWidget()
        self._courses_tree.setHeaderHidden(True)
        left_layout.addWidget(self._courses_tree, stretch=1)

        open_lesson_btn = QPushButton("Открыть занятие")
        open_lesson_btn.setProperty("kind", "primary")
        open_lesson_btn.clicked.connect(self._on_open_lesson_clicked)
        left_layout.addWidget(open_lesson_btn, alignment=Qt.AlignmentFlag.AlignLeft)

        right_col = QVBoxLayout()
        right_col.setSpacing(16)

        course_card = QFrame()
        course_card.setProperty("card", True)
        course_layout = QVBoxLayout(course_card)
        course_layout.setContentsMargins(18, 18, 18, 18)
        course_layout.setSpacing(10)
        course_title = QLabel("Новый курс")
        course_title.setStyleSheet("font-size: 16px; font-weight: 700;")
        course_layout.addWidget(course_title)

        course_form = QHBoxLayout()
        self._new_course_direction = QComboBox()
        self._new_course_name = QLineEdit()
        self._new_course_name.setPlaceholderText("Название курса")
        self._new_course_age = QSpinBox()
        self._new_course_age.setRange(4, 8)
        self._new_course_age.setValue(5)
        course_form.addWidget(self._new_course_direction, stretch=2)
        course_form.addWidget(self._new_course_name, stretch=3)
        course_form.addWidget(self._new_course_age, stretch=1)
        course_layout.addLayout(course_form)

        create_course_btn = QPushButton("Создать курс")
        create_course_btn.setProperty("kind", "success")
        create_course_btn.clicked.connect(self._on_create_course_clicked)
        course_layout.addWidget(create_course_btn, alignment=Qt.AlignmentFlag.AlignLeft)

        lesson_card = QFrame()
        lesson_card.setProperty("card", True)
        lesson_layout = QVBoxLayout(lesson_card)
        lesson_layout.setContentsMargins(18, 18, 18, 18)
        lesson_layout.setSpacing(10)
        lesson_title = QLabel("Новое занятие")
        lesson_title.setStyleSheet("font-size: 16px; font-weight: 700;")
        lesson_layout.addWidget(lesson_title)

        lesson_form = QHBoxLayout()
        self._new_lesson_course = QComboBox()
        self._new_lesson_name = QLineEdit()
        self._new_lesson_name.setPlaceholderText("Название занятия")
        lesson_form.addWidget(self._new_lesson_course, stretch=2)
        lesson_form.addWidget(self._new_lesson_name, stretch=3)
        lesson_layout.addLayout(lesson_form)

        create_lesson_btn = QPushButton("Создать занятие")
        create_lesson_btn.setProperty("kind", "success")
        create_lesson_btn.clicked.connect(self._on_create_lesson_clicked)
        lesson_layout.addWidget(create_lesson_btn, alignment=Qt.AlignmentFlag.AlignLeft)

        right_col.addWidget(course_card)
        right_col.addWidget(lesson_card)
        right_col.addStretch()

        body.addWidget(left_card, stretch=4)
        body.addLayout(right_col, stretch=5)
        layout.addLayout(body, stretch=1)
        return page

    # ---- Экран 3: Редактор занятия (Рисунок 30) ----

    def _build_editor_screen(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)

        right_box = QWidget()
        right_layout = QHBoxLayout(right_box)
        right_layout.setContentsMargins(0, 0, 0, 0)
        preview_btn = QPushButton("Предпросмотр")
        preview_btn.clicked.connect(self._on_preview_clicked)
        to_courses_btn = QPushButton("К курсам")
        to_courses_btn.clicked.connect(self._refresh_courses_screen)
        right_layout.addWidget(preview_btn)
        right_layout.addWidget(to_courses_btn)

        header = QFrame()
        header.setObjectName("Header")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(24, 14, 24, 14)
        self._editor_title_label = QLabel("Занятие")
        self._editor_title_label.setStyleSheet("font-size: 20px; font-weight: 700;")
        header_layout.addWidget(self._editor_title_label)
        header_layout.addStretch()
        header_layout.addWidget(right_box)
        layout.addWidget(header)

        body = QHBoxLayout()
        body.setContentsMargins(24, 20, 24, 20)
        body.setSpacing(18)

        left_card = QFrame()
        left_card.setProperty("card", True)
        left_card.setFixedWidth(280)
        left_layout = QVBoxLayout(left_card)
        left_layout.setContentsMargins(14, 14, 14, 14)
        left_layout.setSpacing(10)
        left_layout.addWidget(QLabel("Задания занятия"))

        self._tasks_list = QListWidget()
        self._tasks_list.currentRowChanged.connect(self._on_task_selected)
        left_layout.addWidget(self._tasks_list, stretch=1)

        new_task_btn = QPushButton("+ Новое задание")
        new_task_btn.clicked.connect(self._prepare_new_task)
        left_layout.addWidget(new_task_btn)

        right_card = QFrame()
        right_card.setProperty("card", True)
        right_layout = QVBoxLayout(right_card)
        right_layout.setContentsMargins(20, 18, 20, 18)
        right_layout.setSpacing(10)

        self._task_header_label = QLabel("Задание")
        self._task_header_label.setStyleSheet("font-size: 16px; font-weight: 700;")
        right_layout.addWidget(self._task_header_label)

        top_row = QHBoxLayout()
        self._task_type_combo = QComboBox()
        self._task_type_combo.addItems(["Выбор картинки", "Поиск числа", "Аудиовопрос"])
        self._task_prompt_input = QLineEdit()
        self._task_prompt_input.setPlaceholderText("Формулировка задания")
        top_row.addWidget(self._task_type_combo, stretch=1)
        top_row.addWidget(self._task_prompt_input, stretch=2)
        right_layout.addWidget(QLabel("Тип задания и формулировка (озвучивается)"))
        right_layout.addLayout(top_row)

        right_layout.addWidget(QLabel("Варианты ответа (отметьте правильный)"))
        options_row = QHBoxLayout()
        self._option_group = QButtonGroup(self)
        self._option_pairs: list[tuple[QRadioButton, QLineEdit]] = []
        for idx in range(4):
            radio = QRadioButton()
            radio.setFixedSize(26, 26)
            edit = QLineEdit()
            edit.setPlaceholderText(f"Вариант {idx + 1}")
            self._option_group.addButton(radio, idx)
            self._option_pairs.append((radio, edit))
            options_row.addWidget(radio)
            options_row.addWidget(edit)
        right_layout.addLayout(options_row)

        right_layout.addWidget(QLabel("Медиаресурсы"))
        media_fields_row = QHBoxLayout()
        media_fields_row.setSpacing(12)

        image_col = QVBoxLayout()
        image_col.setSpacing(4)
        image_lbl = QLabel("Изображение")
        image_lbl.setStyleSheet("color: #6b7280; font-size: 12px; font-weight: 600;")
        self._image_media_field = QLineEdit()
        self._image_media_field.setReadOnly(True)
        self._image_media_field.setPlaceholderText("Изображение не выбрано")
        image_col.addWidget(image_lbl)
        image_col.addWidget(self._image_media_field)

        audio_col = QVBoxLayout()
        audio_col.setSpacing(4)
        audio_lbl = QLabel("Аудио")
        audio_lbl.setStyleSheet("color: #6b7280; font-size: 12px; font-weight: 600;")
        self._audio_media_field = QLineEdit()
        self._audio_media_field.setReadOnly(True)
        self._audio_media_field.setPlaceholderText("Аудио не выбрано")
        audio_col.addWidget(audio_lbl)
        audio_col.addWidget(self._audio_media_field)

        media_fields_row.addLayout(image_col, stretch=1)
        media_fields_row.addLayout(audio_col, stretch=1)
        right_layout.addLayout(media_fields_row)

        media_buttons = QHBoxLayout()
        upload_image_btn = QPushButton("Загрузить изображение")
        upload_image_btn.clicked.connect(
            lambda: self._upload_media_clicked("изображение")
        )
        upload_sound_btn = QPushButton("Загрузить звук")
        upload_sound_btn.clicked.connect(lambda: self._upload_media_clicked("звук"))
        media_buttons.addWidget(upload_image_btn)
        media_buttons.addWidget(upload_sound_btn)
        media_buttons.addStretch()
        right_layout.addLayout(media_buttons)

        save_task_btn = QPushButton("Сохранить задание")
        save_task_btn.setProperty("kind", "success")
        save_task_btn.clicked.connect(self._on_save_task_clicked)
        right_layout.addSpacing(8)
        right_layout.addWidget(save_task_btn, alignment=Qt.AlignmentFlag.AlignLeft)
        right_layout.addStretch()

        body.addWidget(left_card)
        body.addWidget(right_card, stretch=1)
        layout.addLayout(body, stretch=1)
        return page

    # ---- Экран 4: Предпросмотр занятия (Рисунок 31) ----

    def _build_preview_screen(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)

        right_box = QWidget()
        right_layout = QHBoxLayout(right_box)
        right_layout.setContentsMargins(0, 0, 0, 0)
        close_btn = QPushButton("Закрыть")
        close_btn.clicked.connect(self._return_to_editor)
        publish_btn = QPushButton("Опубликовать")
        publish_btn.setProperty("kind", "primary")
        publish_btn.clicked.connect(self._on_publish_clicked)
        right_layout.addWidget(close_btn)
        right_layout.addWidget(publish_btn)

        header = QFrame()
        header.setObjectName("Header")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(24, 14, 24, 14)
        self._preview_title_label = QLabel("Предпросмотр")
        self._preview_title_label.setStyleSheet("font-size: 20px; font-weight: 700;")
        header_layout.addWidget(self._preview_title_label)
        header_layout.addStretch()
        header_layout.addWidget(right_box)
        layout.addWidget(header)

        center = QVBoxLayout()
        center.setAlignment(Qt.AlignmentFlag.AlignCenter)
        center.setSpacing(14)

        frame = QFrame()
        frame.setObjectName("PreviewFrame")
        frame.setFixedSize(680, 430)
        frame.setStyleSheet(
            "QFrame#PreviewFrame { background-color: #fff7e6; border: 6px solid #1f2937; border-radius: 14px; }"
        )
        frame_layout = QVBoxLayout(frame)
        frame_layout.setContentsMargins(24, 18, 24, 18)
        frame_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        frame_layout.setSpacing(12)

        prompt_row = QHBoxLayout()
        prompt_row.setAlignment(Qt.AlignmentFlag.AlignCenter)
        prompt_row.setSpacing(10)

        self._preview_prompt_label = QLabel("")
        self._preview_prompt_label.setStyleSheet("font-size: 22px; font-weight: 800;")
        self._preview_prompt_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._preview_prompt_label.setWordWrap(True)

        self._preview_play_audio_btn = QPushButton("Воспроизвести звук")
        self._preview_play_audio_btn.clicked.connect(
            lambda: self._audio_player.play_file(self._preview_audio_path)
        )
        self._preview_play_audio_btn.hide()

        prompt_row.addWidget(self._preview_prompt_label)
        prompt_row.addWidget(self._preview_play_audio_btn)

        preview_media_card = QFrame()
        preview_media_card.setObjectName("PreviewMediaCard")
        preview_media_card.setFixedSize(440, 190)
        preview_media_card.setStyleSheet(
            "QFrame#PreviewMediaCard { background: #ffffff; border: 2px solid #f0e2c4; border-radius: 12px; }"
        )
        media_card_layout = QVBoxLayout(preview_media_card)
        media_card_layout.setContentsMargins(12, 12, 12, 12)

        self._preview_media_label = QLabel("")
        self._preview_media_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._preview_media_label.setWordWrap(True)
        self._preview_media_label.setStyleSheet(
            "font-size: 38px; background: transparent; border: none;"
        )
        media_card_layout.addWidget(self._preview_media_label, stretch=1)

        self._preview_options_layout = QHBoxLayout()
        self._preview_options_layout.setSpacing(12)
        self._preview_options_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        frame_layout.addLayout(prompt_row)
        frame_layout.addWidget(
            preview_media_card, alignment=Qt.AlignmentFlag.AlignCenter
        )
        frame_layout.addLayout(self._preview_options_layout)

        nav_row = QHBoxLayout()
        nav_row.setAlignment(Qt.AlignmentFlag.AlignCenter)
        prev_btn = QPushButton("<")
        prev_btn.clicked.connect(lambda: self._shift_preview(-1))
        self._preview_counter_label = QLabel("Задание 0 из 0")
        self._preview_counter_label.setStyleSheet("font-weight: 700; font-size: 15px;")
        next_btn = QPushButton(">")
        next_btn.clicked.connect(lambda: self._shift_preview(1))
        nav_row.addWidget(prev_btn)
        nav_row.addWidget(self._preview_counter_label)
        nav_row.addWidget(next_btn)

        hint = QLabel("Так задание увидит ребёнок")
        hint.setStyleSheet("color: #6b7280;")

        center.addWidget(frame)
        center.addLayout(nav_row)
        center.addWidget(hint, alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addLayout(center, stretch=1)
        return page

    # ---- Методы по базовой диаграмме классов ----

    def open_window(self) -> None:
        self.open()
        self.show()
        self.raise_()
        self.activateWindow()

    def open(self) -> None:
        """UML: +открыть()."""
        self.setWindowTitle("🦉 Совёнок — Выбор методиста")
        clear_layout(self._methodologist_list_layout)
        self._methodologist_buttons.clear()

        methodologists = self._editor.get_all_methodologists()
        for idx, item in enumerate(methodologists):
            btn = QPushButton(item.name)
            btn.clicked.connect(
                lambda _checked=False, mid=item.id: self._highlight_methodologist(mid)
            )
            self._methodologist_buttons[item.id] = btn
            self._methodologist_list_layout.addWidget(btn)
            if idx == 0:
                self._selected_methodologist_id = item.id

        self._highlight_methodologist(self._selected_methodologist_id)
        self._stack.setCurrentWidget(self._select_methodologist_screen)

    def select_methodologist(self, methodologist_id: int) -> None:
        """UML: +выбратьМетодиста(идМетодиста: int)."""
        methodologist = self._editor.find_methodologist(methodologist_id)
        if methodologist is None:
            return
        self._current_methodologist = methodologist
        self._refresh_courses_screen()

    def create_course(self, direction: LearningDirection, title: str, age: int) -> None:
        """UML: +создатьКурс(направление, название, возраст)."""
        if self._current_methodologist is None:
            return
        self._editor.create_course(self._current_methodologist, direction, title, age)
        self._refresh_courses_screen()

    def create_lesson(self, course: Course, title: str) -> None:
        """UML: +создатьЗанятие(курс: Курс, название: str)."""
        self._editor.create_lesson(course, title)
        self._refresh_courses_screen()

    def add_task(
        self,
        lesson: Lesson,
        task_type: str,
        prompt: str,
        options: list[str],
        correct_answer: str,
    ) -> None:
        """UML: +добавитьЗадание(занятие, тип, формулировка, варианты, правильныйОтвет)."""
        task = self._editor.add_task(lesson, task_type, prompt, options, correct_answer)
        self._current_task = task
        self._refresh_editor_tasks(select_task=task)

    def upload_media_resource(
        self, task: Task, file_path: str, resource_type: str
    ) -> None:
        """UML: +загрузитьМедиаресурс(задание: Задание, файл: str, тип: str)."""
        self._editor.upload_media_resource(task, file_path, resource_type)
        self._update_media_label()

    def preview_lesson(self, lesson: Lesson) -> None:
        """UML: +проверитьВПредпросмотре(занятие: Занятие)."""
        self._current_lesson = lesson
        tasks = self._catalog.get_tasks(lesson.id)
        self._show_preview(tasks)

    def publish_lesson(self, lesson: Lesson) -> None:
        """UML: +опубликоватьЗанятие(занятие: Занятие)."""
        remarks = self._editor.publish_lesson(lesson)
        if remarks:
            self._show_remarks(remarks)
            return
        self._refresh_courses_screen()

    def _show_preview(self, tasks: list[Task]) -> None:
        """UML: #показатьПредпросмотр(задания: list[Задание])."""
        self._preview_tasks = tasks
        self._preview_index = 0
        if self._current_task is not None:
            for idx, task in enumerate(tasks):
                if task.id == self._current_task.id:
                    self._preview_index = idx
                    break
        lesson_title = self._current_lesson.title if self._current_lesson else ""
        self._preview_title_label.setText(f"Предпросмотр: «{lesson_title}»")
        self.setWindowTitle("🦉 Совёнок — Предпросмотр занятия")
        self._render_preview_task()
        self._stack.setCurrentWidget(self._preview_screen)

    def _show_remarks(self, remarks: list[str]) -> None:
        """UML: -показатьЗамечания(замечания: list[str])."""
        dialog = LessonRemarksDialog(remarks, self)
        dialog.exec()
        self._return_to_editor()

    # ---- Внутренние обработчики интерфейса ----

    def _highlight_methodologist(self, methodologist_id: int) -> None:
        self._selected_methodologist_id = methodologist_id
        for mid, btn in self._methodologist_buttons.items():
            btn.setProperty("kind", "primary" if mid == methodologist_id else "")
            btn.style().unpolish(btn)
            btn.style().polish(btn)

    def _refresh_courses_screen(self) -> None:
        if self._current_methodologist is None:
            return
        self.setWindowTitle("🦉 Совёнок — Курсы и занятия")
        self._methodologist_name_label.setText(self._current_methodologist.name)

        self._courses_tree.clear()
        self._new_course_direction.clear()
        self._new_lesson_course.clear()

        directions = self._catalog.get_directions()
        for direction in directions:
            self._new_course_direction.addItem(direction.title, direction)

        courses = self._editor.get_methodologist_courses(self._current_methodologist)
        for course in courses:
            self._new_lesson_course.addItem(course.title, course)

        for direction in directions:
            dir_courses = [c for c in direction.courses if c in courses]
            if not dir_courses:
                continue
            dir_item = QTreeWidgetItem([direction.title])
            self._courses_tree.addTopLevelItem(dir_item)
            for course in dir_courses:
                course_item = QTreeWidgetItem(
                    [f"{course.title} ({course.recommended_age} лет)"]
                )
                dir_item.addChild(course_item)
                for idx, lesson in enumerate(course.lessons, 1):
                    status = "опубликовано" if lesson.is_published else "черновик"
                    lesson_item = QTreeWidgetItem([f"{idx}. {lesson.title} [{status}]"])
                    lesson_item.setData(0, Qt.ItemDataRole.UserRole, lesson)
                    course_item.addChild(lesson_item)
            dir_item.setExpanded(True)
            for i in range(dir_item.childCount()):
                dir_item.child(i).setExpanded(True)  # type: ignore

        self._stack.setCurrentWidget(self._courses_screen)

    def _on_create_course_clicked(self) -> None:
        direction = self._new_course_direction.currentData()
        title = self._new_course_name.text().strip()
        if direction is None or not title:
            return
        self.create_course(direction, title, self._new_course_age.value())
        self._new_course_name.clear()

    def _on_create_lesson_clicked(self) -> None:
        course = self._new_lesson_course.currentData()
        title = self._new_lesson_name.text().strip()
        if course is None or not title:
            return
        self.create_lesson(course, title)
        self._new_lesson_name.clear()

    def _on_open_lesson_clicked(self) -> None:
        item = self._courses_tree.currentItem()
        if item is None:
            return
        lesson = item.data(0, Qt.ItemDataRole.UserRole)
        if not isinstance(lesson, Lesson):
            return
        self._open_lesson_editor(lesson)

    def _open_lesson_editor(self, lesson: Lesson) -> None:
        self._current_lesson = lesson
        status = "опубликовано" if lesson.is_published else "черновик"
        self._editor_title_label.setText(f"Занятие «{lesson.title}» [{status}]")
        self.setWindowTitle("🦉 Совёнок — Редактор занятия")
        self._refresh_editor_tasks()
        self._stack.setCurrentWidget(self._editor_screen)

    def _refresh_editor_tasks(self, select_task: Optional[Task] = None) -> None:
        if self._current_lesson is None:
            return
        self._tasks_list.clear()
        tasks = self._catalog.get_tasks(self._current_lesson.id)
        target_row = 0
        for idx, task in enumerate(tasks):
            item = QListWidgetItem(f"{idx + 1}. {task.prompt}")
            item.setData(Qt.ItemDataRole.UserRole, task)
            self._tasks_list.addItem(item)
            if select_task is not None and task is select_task:
                target_row = idx

        if tasks:
            self._tasks_list.setCurrentRow(target_row)
        else:
            self._prepare_new_task()

    def _on_task_selected(self, row: int) -> None:
        if row < 0:
            return
        item = self._tasks_list.item(row)
        task = item.data(Qt.ItemDataRole.UserRole) if item else None
        if not isinstance(task, Task):
            return
        self._current_task = task
        self._task_header_label.setText(f"Задание {row + 1}")
        self._task_type_combo.setCurrentText(task.task_type)
        self._task_prompt_input.setText(task.prompt)

        self._option_group.setExclusive(False)
        for idx, (radio, edit) in enumerate(self._option_pairs):
            option_text = (
                task.answer_options[idx] if idx < len(task.answer_options) else ""
            )
            edit.setText(option_text)
            radio.setChecked(bool(option_text) and option_text == task.correct_answer)
        self._option_group.setExclusive(True)

        self._update_media_label()

    def _prepare_new_task(self) -> None:
        self._current_task = None
        self._tasks_list.blockSignals(True)
        self._tasks_list.setCurrentRow(-1)
        self._tasks_list.clearSelection()
        self._tasks_list.blockSignals(False)
        self._task_header_label.setText("Новое задание")
        self._task_prompt_input.clear()
        self._option_group.setExclusive(False)
        for radio, edit in self._option_pairs:
            edit.clear()
            radio.setChecked(False)
        self._option_group.setExclusive(True)
        self._image_media_field.clear()
        self._audio_media_field.clear()
        self._image_media_field.setPlaceholderText("Сначала сохраните задание")
        self._audio_media_field.setPlaceholderText("Сначала сохраните задание")

    def _update_media_label(self) -> None:
        self._image_media_field.setPlaceholderText("Изображение не выбрано")
        self._audio_media_field.setPlaceholderText("Аудио не выбрано")
        self._image_media_field.clear()
        self._audio_media_field.clear()

        if self._current_task is None:
            return

        image_media = next(
            (
                m
                for m in self._current_task.media_resources
                if m.resource_type == "изображение"
            ),
            None,
        )
        audio_media = next(
            (
                m
                for m in self._current_task.media_resources
                if m.resource_type == "звук"
            ),
            None,
        )

        if image_media is not None:
            image_display = (
                os.path.basename(image_media.file_path)
                if os.path.isfile(image_media.file_path)
                else image_media.file_path
            )
            self._image_media_field.setText(image_display)

        if audio_media is not None:
            audio_display = (
                os.path.basename(audio_media.file_path)
                if os.path.isfile(audio_media.file_path)
                else audio_media.file_path
            )
            self._audio_media_field.setText(audio_display)

    def _upload_media_clicked(self, resource_type: str) -> None:
        if self._current_task is None:
            return
        file_filter = (
            "Изображения (*.png *.jpg *.jpeg *.bmp *.gif *.webp);;Все файлы (*)"
            if resource_type == "изображение"
            else "Аудиофайлы (*.mp3 *.wav *.ogg);;Все файлы (*)"
        )
        file_path, _ = QFileDialog.getOpenFileName(
            self, f"Выберите файл ({resource_type})", "", file_filter
        )
        if not file_path:
            return
        self.upload_media_resource(self._current_task, file_path, resource_type)

    def _on_save_task_clicked(self) -> None:
        if self._current_lesson is None:
            return
        prompt = self._task_prompt_input.text().strip()
        if not prompt:
            return
        options = [
            edit.text().strip() for _, edit in self._option_pairs if edit.text().strip()
        ]
        checked_id = self._option_group.checkedId()
        correct_answer = ""
        if 0 <= checked_id < len(self._option_pairs):
            correct_answer = self._option_pairs[checked_id][1].text().strip()

        task_type = self._task_type_combo.currentText()
        if self._current_task is None:
            self.add_task(
                self._current_lesson, task_type, prompt, options, correct_answer
            )
        else:
            self._current_task.task_type = task_type
            self._current_task.prompt = prompt
            self._current_task.answer_options = options
            self._current_task.correct_answer = correct_answer
            self._editor.save_task(self._current_task)
            self._refresh_editor_tasks(select_task=self._current_task)

    def _on_preview_clicked(self) -> None:
        if self._current_lesson is not None:
            self.preview_lesson(self._current_lesson)

    def _render_preview_task(self) -> None:
        clear_layout(self._preview_options_layout)
        total = len(self._preview_tasks)
        if total == 0:
            self._audio_player.stop()
            self._preview_play_audio_btn.hide()
            self._preview_prompt_label.setText("В занятии пока нет заданий")
            render_media_on_label(self._preview_media_label, "", 410, 160)
            self._preview_counter_label.setText("Задание 0 из 0")
            return

        task = self._preview_tasks[self._preview_index]
        self._preview_prompt_label.setText(task.prompt)
        images = [
            m.file_path
            for m in task.media_resources
            if m.resource_type == "изображение"
        ]
        sounds = [
            m.file_path for m in task.media_resources if m.resource_type == "звук"
        ]
        render_media_on_label(
            self._preview_media_label, images[-1] if images else "", 410, 160
        )

        self._preview_audio_path = sounds[-1] if sounds else ""
        if self._preview_audio_path and os.path.isfile(self._preview_audio_path):
            self._preview_play_audio_btn.show()
            self._audio_player.play_file(self._preview_audio_path)
        else:
            self._audio_player.stop()
            self._preview_play_audio_btn.hide()

        for option in task.answer_options:
            btn = QPushButton(option)
            btn.setMinimumSize(90, 56)
            self._preview_options_layout.addWidget(btn)
        self._preview_counter_label.setText(
            f"Задание {self._preview_index + 1} из {total}"
        )

    def _shift_preview(self, delta: int) -> None:
        if not self._preview_tasks:
            return
        new_index = self._preview_index + delta
        if 0 <= new_index < len(self._preview_tasks):
            self._preview_index = new_index
            self._render_preview_task()

    def _on_publish_clicked(self) -> None:
        self._audio_player.stop()
        if self._current_lesson is not None:
            self.publish_lesson(self._current_lesson)

    def _return_to_editor(self) -> None:
        self._audio_player.stop()
        if self._current_lesson is not None:
            self._open_lesson_editor(self._current_lesson)

    def _on_return_to_children(self) -> None:
        self._audio_player.stop()
        self.returned_to_children.emit()
        self._switching_window = True
        self.hide()
        self._switching_window = False

    def closeEvent(self, event: QCloseEvent) -> None:
        self._audio_player.stop()
        if not self._switching_window:
            QApplication.quit()
        event.accept()
