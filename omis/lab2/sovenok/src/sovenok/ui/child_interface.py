from __future__ import annotations
import os

from typing import TYPE_CHECKING, Optional

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from sovenok.data.models import (
    Award,
    Child,
    LearningDirection,
    LessonResult,
    LessonSession,
    Task,
)
from sovenok.logic.services import (
    ContentCatalog,
    LessonRunner,
    ParentalControl,
    ProfileManager,
)
from sovenok.ui.styles import (
    AudioPlayer,
    KID_STYLE,
    clear_layout,
    render_media_on_label,
)

if TYPE_CHECKING:
    from sovenok.ui.methodologist_interface import MethodologistInterface
    from sovenok.ui.parent_interface import ParentInterface


class NewAwardDialog(QDialog):
    """Модальное окно «Новая награда» (Рисунок 21)."""

    def __init__(self, award: Award, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("🦉 Совёнок — Новая награда")
        self.setFixedSize(440, 380)
        self.setStyleSheet(
            "QDialog { background-color: #fffdf5; border: 4px solid #f59e0b; border-radius: 16px; }"
            + KID_STYLE
        )
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(14)

        heading = QLabel("Новая награда!")
        heading.setStyleSheet("font-size: 22px; font-weight: 800; color: #b45309;")
        heading.setAlignment(Qt.AlignmentFlag.AlignCenter)

        medal_badge = QLabel("МЕДАЛЬ")
        medal_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        medal_badge.setFixedSize(120, 120)
        medal_badge.setStyleSheet(
            "background-color: #fef3c7; color: #b45309; border: 4px solid #f59e0b; "
            "border-radius: 60px; font-size: 18px; font-weight: 800;"
        )

        title = QLabel(f"«{award.title}»")
        title.setStyleSheet("font-size: 26px; font-weight: 800;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        condition = QLabel(f"За {award.required_stars} звёзд")
        condition.setStyleSheet("font-size: 16px; color: #6b7280;")
        condition.setAlignment(Qt.AlignmentFlag.AlignCenter)

        collect_btn = QPushButton("Забрать")
        collect_btn.setProperty("kind", "warning")
        collect_btn.setMinimumSize(180, 46)
        collect_btn.clicked.connect(self.accept)

        layout.addWidget(heading)
        layout.addWidget(medal_badge, alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)
        layout.addWidget(condition)
        layout.addWidget(collect_btn, alignment=Qt.AlignmentFlag.AlignCenter)


class ChildInterface(QMainWindow):
    """Класс <<UI>> ИнтерфейсРебёнка (Рисунки 15–21, 34)."""

    def __init__(
        self,
        profiles: ProfileManager,
        control: ParentalControl,
        catalog: ContentCatalog,
        runner: LessonRunner,
        parent_section: ParentInterface,
        methodologist_workspace: MethodologistInterface,
    ) -> None:
        super().__init__()
        self._profiles = profiles
        self._control = control
        self._catalog = catalog
        self._runner = runner
        self._parent_section = parent_section
        self._methodologist_workspace = methodologist_workspace

        self._current_task_index: int = 0
        self._current_child: Optional[Child] = None
        self._current_session: Optional[LessonSession] = None
        self._selected_direction: Optional[LearningDirection] = None
        self._last_award: Optional[Award] = None
        self._wrong_option: Optional[str] = None
        self._switching_window: bool = False

        self._audio_player = AudioPlayer()
        self._current_audio_path: str = ""

        # Таймер проверки дневного лимита каждые 60 с (раздел 12.1)
        self._limit_timer = QTimer(self)
        self._limit_timer.setInterval(60_000)
        self._limit_timer.timeout.connect(self._check_limit_on_timer)

        self.setWindowTitle("🦉 Совёнок — Выбор профиля")
        self.resize(1060, 700)

        root = QWidget()
        root.setObjectName("KidRoot")
        root.setStyleSheet(KID_STYLE)
        self.setCentralWidget(root)

        main_layout = QVBoxLayout(root)
        main_layout.setContentsMargins(0, 0, 0, 0)

        self._stack = QStackedWidget()
        main_layout.addWidget(self._stack)

        self._profile_screen = self._build_profile_screen()
        self._rest_screen = self._build_rest_screen()
        self._lesson_select_screen = self._build_lesson_select_screen()
        self._task_screen = self._build_task_screen()
        self._result_screen = self._build_result_screen()

        for screen in (
            self._profile_screen,
            self._rest_screen,
            self._lesson_select_screen,
            self._task_screen,
            self._result_screen,
        ):
            self._stack.addWidget(screen)

    # --- Построение экранов ---

    def _build_kid_header(self, right_widget: QWidget) -> QWidget:
        header = QWidget()
        layout = QHBoxLayout(header)
        layout.setContentsMargins(24, 16, 24, 8)
        logo = QLabel("🦉 Совёнок")
        logo.setStyleSheet("font-size: 24px; font-weight: 800; color: #8a5a00;")
        layout.addWidget(logo)
        layout.addStretch()
        layout.addWidget(right_widget)
        return header

    def _build_profile_screen(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.addWidget(self._build_kid_header(QWidget()))

        center = QVBoxLayout()
        center.setAlignment(Qt.AlignmentFlag.AlignCenter)

        heading = QLabel("Кто сегодня занимается?")
        heading.setStyleSheet("font-size: 32px; font-weight: 800;")
        heading.setAlignment(Qt.AlignmentFlag.AlignCenter)

        subtitle = QLabel(
            "Нажми на свою карточку"
        )
        subtitle.setStyleSheet("font-size: 15px; color: #6b7280;")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self._avatars_layout = QHBoxLayout()
        self._avatars_layout.setSpacing(28)
        self._avatars_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        center.addWidget(heading)
        center.addWidget(subtitle)
        center.addSpacing(20)
        center.addLayout(self._avatars_layout)
        layout.addLayout(center, stretch=1)

        footer = QHBoxLayout()
        footer.setContentsMargins(24, 8, 24, 20)
        footer.addStretch()

        parent_btn = QPushButton("Родителям")
        parent_btn.clicked.connect(self.open_parent_section)

        methodologist_btn = QPushButton("Методисту")
        methodologist_btn.clicked.connect(self.open_methodologist_workspace)

        footer.addWidget(parent_btn)
        footer.addWidget(methodologist_btn)
        layout.addLayout(footer)
        return widget

    def _build_rest_screen(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        self._rest_badge = QLabel("")
        self._rest_badge.setStyleSheet("font-size: 16px; font-weight: 700;")
        layout.addWidget(self._build_kid_header(self._rest_badge))

        center = QVBoxLayout()
        center.setAlignment(Qt.AlignmentFlag.AlignCenter)
        center.setSpacing(14)

        icon_box = QLabel("😴")
        icon_box.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_box.setFixedSize(164, 164)
        icon_box.setStyleSheet(
            "background-color: #e0e7ff; border-radius: 82px; font-size: 88px;"
        )

        heading = QLabel("На сегодня всё!")
        heading.setStyleSheet("font-size: 32px; font-weight: 800;")
        heading.setAlignment(Qt.AlignmentFlag.AlignCenter)

        desc = QLabel("Время занятий закончилось.\nОтдохни и приходи завтра!")
        desc.setStyleSheet("font-size: 19px; color: #6b7280;")
        desc.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self._rest_limit_label = QLabel("Дневной лимит: 30 минут")
        self._rest_limit_label.setStyleSheet(
            "background: #e0e7ff; color: #3730a3; padding: 6px 14px; "
            "border-radius: 12px; font-weight: 700;"
        )

        exit_btn = QPushButton("Выйти")
        exit_btn.setProperty("kind", "primary")
        exit_btn.setMinimumSize(180, 46)
        exit_btn.clicked.connect(self.show_profile_selection)

        center.addWidget(icon_box, alignment=Qt.AlignmentFlag.AlignCenter)
        center.addWidget(heading)
        center.addWidget(desc)
        center.addWidget(self._rest_limit_label, alignment=Qt.AlignmentFlag.AlignCenter)
        center.addWidget(exit_btn, alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addLayout(center, stretch=1)
        return widget

    def _build_lesson_select_screen(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        self._lesson_badge = QLabel("")
        self._lesson_badge.setStyleSheet("font-size: 16px; font-weight: 700;")
        layout.addWidget(self._build_kid_header(self._lesson_badge))

        content = QVBoxLayout()
        content.setContentsMargins(24, 8, 24, 8)
        content.setSpacing(14)

        self._directions_layout = QHBoxLayout()
        self._directions_layout.setAlignment(Qt.AlignmentFlag.AlignLeft)
        content.addLayout(self._directions_layout)

        courses_label = QLabel("Курсы и доступные занятия")
        courses_label.setStyleSheet(
            "font-size: 16px; font-weight: 700; color: #4b5563;"
        )
        content.addWidget(courses_label)

        self._courses_layout = QHBoxLayout()
        self._courses_layout.setAlignment(Qt.AlignmentFlag.AlignLeft)
        content.addLayout(self._courses_layout)

        self._lessons_layout = QHBoxLayout()
        self._lessons_layout.setSpacing(18)
        self._lessons_layout.setAlignment(Qt.AlignmentFlag.AlignLeft)
        content.addLayout(self._lessons_layout)
        content.addStretch()
        layout.addLayout(content, stretch=1)

        footer = QHBoxLayout()
        footer.setContentsMargins(24, 8, 24, 20)
        switch_btn = QPushButton("Сменить профиль")
        switch_btn.clicked.connect(self.show_profile_selection)
        footer.addWidget(switch_btn)
        footer.addStretch()
        layout.addLayout(footer)
        return widget

    def _build_task_screen(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)

        self._task_progress_label = QLabel("")
        self._task_progress_label.setStyleSheet("font-size: 16px; font-weight: 700;")
        layout.addWidget(self._build_kid_header(self._task_progress_label))

        body = QVBoxLayout()
        body.setContentsMargins(24, 8, 24, 24)
        body.setSpacing(16)

        prompt_row = QHBoxLayout()
        prompt_row.setAlignment(Qt.AlignmentFlag.AlignCenter)
        prompt_row.setSpacing(12)

        self._task_prompt_label = QLabel("")
        self._task_prompt_label.setStyleSheet("font-size: 28px; font-weight: 800;")
        self._task_prompt_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self._replay_audio_btn = QPushButton("Воспроизвести звук")
        self._replay_audio_btn.clicked.connect(
            lambda: self._audio_player.play_file(self._current_audio_path)
        )
        self._replay_audio_btn.hide()

        prompt_row.addWidget(self._task_prompt_label)
        prompt_row.addWidget(self._replay_audio_btn)
        body.addLayout(prompt_row)

        middle = QHBoxLayout()
        middle.setSpacing(18)

        # Левая метка неверного ответа (видна в состоянии Подсказка)
        self._wrong_badge = QLabel("Не совсем так")
        self._wrong_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._wrong_badge.setFixedWidth(180)
        self._wrong_badge.setStyleSheet(
            "background-color: #ffffff; border: 2px solid #f0e2c4; border-radius: 14px; "
            "color: #b91c1c; font-size: 16px; font-weight: 700; padding: 12px;"
        )
        self._wrong_badge.hide()

        # Центральная карточка — только изображение, без текста пути к аудио
        media_card = QFrame()
        media_card.setProperty("card", True)
        media_card.setFixedSize(480, 210)
        media_layout = QVBoxLayout(media_card)
        media_layout.setContentsMargins(14, 14, 14, 14)

        self._task_media_label = QLabel("")
        self._task_media_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._task_media_label.setWordWrap(True)
        self._task_media_label.setStyleSheet("font-size: 42px; color: #374151;")
        media_layout.addWidget(self._task_media_label, stretch=1)

        # Правая панель подсказки (состояние Подсказка, Рисунок 19)
        self._hint_frame = QFrame()
        self._hint_frame.setProperty("hint", True)
        self._hint_frame.setFixedWidth(250)
        hint_layout = QVBoxLayout(self._hint_frame)
        hint_title = QLabel("Подсказка")
        hint_title.setStyleSheet("font-size: 16px; font-weight: 800;")
        self._hint_text = QLabel("Давай подумаем вместе и попробуем ещё раз!")
        self._hint_text.setWordWrap(True)
        self._hint_text.setStyleSheet("font-size: 14px;")
        hint_layout.addWidget(hint_title)
        hint_layout.addWidget(self._hint_text)
        self._hint_frame.hide()

        middle.addStretch()
        middle.addWidget(self._wrong_badge, alignment=Qt.AlignmentFlag.AlignVCenter)
        middle.addWidget(media_card)
        middle.addWidget(self._hint_frame, alignment=Qt.AlignmentFlag.AlignVCenter)
        middle.addStretch()
        body.addLayout(middle)

        self._answers_layout = QHBoxLayout()
        self._answers_layout.setSpacing(24)
        self._answers_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        body.addLayout(self._answers_layout)
        body.addStretch()

        layout.addLayout(body, stretch=1)
        return widget

    def _build_result_screen(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        self._result_badge = QLabel("")
        self._result_badge.setStyleSheet("font-size: 16px; font-weight: 700;")
        layout.addWidget(self._build_kid_header(self._result_badge))

        center = QVBoxLayout()
        center.setAlignment(Qt.AlignmentFlag.AlignCenter)
        center.setSpacing(16)

        self._result_heading = QLabel("Молодец!")
        self._result_heading.setStyleSheet("font-size: 34px; font-weight: 800;")
        self._result_heading.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self._result_stars_label = QLabel("")
        self._result_stars_label.setStyleSheet(
            "font-size: 28px; font-weight: 800; color: #b45309; "
            "background-color: #fef3c7; padding: 14px 28px; border-radius: 16px;"
        )
        self._result_stars_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self._result_details_label = QLabel("")
        self._result_details_label.setStyleSheet("font-size: 20px;")
        self._result_details_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        next_btn = QPushButton("Дальше")
        next_btn.setProperty("kind", "success")
        next_btn.setMinimumSize(200, 48)
        next_btn.clicked.connect(self._on_result_next_clicked)

        center.addWidget(self._result_heading)
        center.addWidget(
            self._result_stars_label, alignment=Qt.AlignmentFlag.AlignCenter
        )
        center.addWidget(self._result_details_label)
        center.addWidget(next_btn, alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addLayout(center, stretch=1)
        return widget

    # --- Методы класса ИнтерфейсРебёнка из base.puml ---

    def show_profile_selection(self) -> None:
        """показатьВыборПрофиля()."""
        self._audio_player.stop()
        self._limit_timer.stop()
        self._current_child = None
        self._current_session = None
        self.setWindowTitle("🦉 Совёнок — Выбор профиля")

        clear_layout(self._avatars_layout)
        children = self._profiles.get_child_profiles()
        circle_colors = ["#ffe1c7", "#e6dcff", "#d9f2ff", "#dcfce7", "#fef3c7"]

        for idx, child in enumerate(children):
            card_btn = QPushButton()
            card_btn.setProperty("kind", "card")
            card_btn.setFixedSize(235, 275)

            card_layout = QVBoxLayout(card_btn)
            card_layout.setContentsMargins(16, 20, 16, 18)
            card_layout.setSpacing(10)
            card_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

            bg_color = circle_colors[idx % len(circle_colors)]
            avatar_label = QLabel(child.avatar)
            avatar_label.setFixedSize(144, 144)
            avatar_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            avatar_label.setStyleSheet(
                f"background-color: {bg_color}; border-radius: 72px; font-size: 74px;"
            )
            avatar_label.setAttribute(
                Qt.WidgetAttribute.WA_TransparentForMouseEvents, True
            )

            name_label = QLabel(child.name)
            name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            name_label.setStyleSheet(
                "font-size: 24px; font-weight: 800; color: #1f2937;"
            )
            name_label.setAttribute(
                Qt.WidgetAttribute.WA_TransparentForMouseEvents, True
            )

            age_label = QLabel(f"{child.age} лет")
            age_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            age_label.setStyleSheet(
                "font-size: 14px; color: #6b7280; font-weight: 600;"
            )
            age_label.setAttribute(
                Qt.WidgetAttribute.WA_TransparentForMouseEvents, True
            )

            card_layout.addWidget(avatar_label, alignment=Qt.AlignmentFlag.AlignCenter)
            card_layout.addWidget(name_label)
            card_layout.addWidget(age_label)

            card_btn.clicked.connect(
                lambda _=False, cid=child.id: self.click_avatar(cid)
            )
            self._avatars_layout.addWidget(card_btn)

        self._stack.setCurrentWidget(self._profile_screen)

    def click_avatar(self, child_id: int) -> None:
        """нажатьАватар(идРебёнка: int)."""
        child = self._profiles.enter_profile(child_id)
        if child is None:
            return
        self._current_child = child
        if self._control.check_limit(child):
            self._show_rest_screen()
        else:
            self._open_lesson_selection()

    def select_lesson(self, lesson_id: int) -> None:
        """выбратьЗанятие(идЗанятия: int)."""
        if self._current_child is None:
            return
        session = self._runner.start_lesson(self._current_child, lesson_id)
        self._current_session = session
        self._current_task_index = 0
        self._wrong_option = None

        tasks = session.lesson.tasks if session.lesson else []
        if not tasks:
            return

        self._limit_timer.start()
        self._show_and_speak_task(tasks[0])

    def select_answer(self, option: str) -> None:
        """выбратьОтвет(вариант: str)."""
        if self._current_session is None or self._current_session.lesson is None:
            return
        tasks = self._current_session.lesson.tasks
        current_task = tasks[self._current_task_index]

        is_correct = self._runner.submit_answer(
            self._current_session, current_task, option
        )
        if not is_correct:
            self._wrong_option = option
            self._show_hint(current_task)
            return

        self._wrong_option = None
        if self._current_task_index + 1 < len(tasks):
            self._current_task_index += 1
            self._show_and_speak_task(tasks[self._current_task_index])
        else:
            self._limit_timer.stop()
            result, award = self._runner.finish_lesson(self._current_session)
            self._show_result(result, award)

    def open_parent_section(self) -> None:
        """открытьРазделРодителя()."""
        self._parent_section.open_window()
        self._switching_window = True
        self.hide()
        self._switching_window = False

    def open_methodologist_workspace(self) -> None:
        """открытьРабочееМестоМетодиста()."""
        self._methodologist_workspace.open_window()
        self._switching_window = True
        self.hide()
        self._switching_window = False

    def _show_rest_screen(self) -> None:
        """показатьЭкранОтдыха()."""
        self._audio_player.stop()
        self._limit_timer.stop()
        self.setWindowTitle("🦉 Совёнок — Экран отдыха")
        if self._current_child:
            stars = (
                self._current_child.progress.total_stars
                if self._current_child.progress
                else 0
            )
            settings = self._control.get_settings(self._current_child)
            self._rest_badge.setText(
                f"{self._current_child.avatar} {self._current_child.name}  |  Звёзды: {stars}"
            )
            self._rest_limit_label.setText(
                f"Дневной лимит: {settings.daily_time_limit} минут"
            )
        self._stack.setCurrentWidget(self._rest_screen)

    def _show_and_speak_task(self, task: Task) -> None:
        """показатьИОзвучитьЗадание(задание: Задание)."""
        self.setWindowTitle("🦉 Совёнок — Задание")
        lesson = self._current_session.lesson if self._current_session else None
        total = len(lesson.tasks) if lesson else 1
        lesson_name = lesson.title if lesson else ""
        self._task_progress_label.setText(
            f"{lesson_name}  |  Задание {self._current_task_index + 1} из {total}"
        )
        self._task_prompt_label.setText(task.prompt)

        images = [
            m.file_path
            for m in task.media_resources
            if m.resource_type == "изображение"
        ]
        sounds = [
            m.file_path for m in task.media_resources if m.resource_type == "звук"
        ]
        render_media_on_label(
            self._task_media_label, images[-1] if images else "", 440, 180
        )

        self._current_audio_path = sounds[-1] if sounds else ""
        if self._current_audio_path and os.path.isfile(self._current_audio_path):
            self._replay_audio_btn.show()
            self._audio_player.play_file(self._current_audio_path)
        else:
            self._audio_player.stop()
            self._replay_audio_btn.hide()

        self._wrong_badge.hide()
        self._hint_frame.hide()
        self._render_answer_buttons(task)
        self._stack.setCurrentWidget(self._task_screen)

    def _show_hint(self, task: Task) -> None:
        """показатьПодсказку(задание: Задание)."""
        self.setWindowTitle("🦉 Совёнок — Подсказка")
        self._wrong_badge.show()
        self._hint_text.setText(
            f"Давай внимательно посмотрим на задание «{task.prompt}» и попробуем ещё раз!"
        )
        self._hint_frame.show()
        self._render_answer_buttons(task)

    def _show_result(self, result: LessonResult, award: Optional[Award]) -> None:
        """показатьРезультат(результат: РезультатЗанятия, награда: Награда)."""
        self._audio_player.stop()
        self.setWindowTitle("🦉 Совёнок — Результат занятия")
        self._last_award = award
        avatar = self._current_child.avatar if self._current_child else ""
        child_name = self._current_child.name if self._current_child else ""
        stars_total = (
            self._current_child.progress.total_stars
            if self._current_child and self._current_child.progress
            else 0
        )
        total_tasks = (
            len(self._current_session.lesson.tasks)
            if self._current_session and self._current_session.lesson
            else result.correct_answers
        )
        self._result_badge.setText(f"{avatar} {child_name}  |  Звёзды: {stars_total}")
        self._result_heading.setText(f"Молодец, {child_name}!")
        self._result_stars_label.setText(f"Звёзд за занятие: {result.stars} из 3")
        self._result_details_label.setText(
            f"Выполнено заданий: {result.correct_answers} из {total_tasks}"
        )
        self._stack.setCurrentWidget(self._result_screen)

    # --- Вспомогательные методы ---

    def _render_answer_buttons(self, task: Task) -> None:
        clear_layout(self._answers_layout)
        for option in task.answer_options:
            btn = QPushButton(option)
            kind = "answer_bad" if option == self._wrong_option else "answer"
            btn.setProperty("kind", kind)
            btn.clicked.connect(lambda _=False, opt=option: self.select_answer(opt))
            self._answers_layout.addWidget(btn)

    def _open_lesson_selection(self) -> None:
        if self._current_child is None:
            return
        self.setWindowTitle("🦉 Совёнок — Выбор занятия")
        stars = (
            self._current_child.progress.total_stars
            if self._current_child.progress
            else 0
        )
        self._lesson_badge.setText(
            f"{self._current_child.avatar} {self._current_child.name}  |  Звёзды: {stars}"
        )

        settings = self._control.get_settings(self._current_child)
        directions = settings.available_directions
        if self._selected_direction not in directions:
            self._selected_direction = directions[0] if directions else None

        clear_layout(self._directions_layout)
        for direction in directions:
            tab_btn = QPushButton(direction.title)
            if direction is self._selected_direction:
                tab_btn.setProperty("kind", "primary")
            tab_btn.clicked.connect(
                lambda _=False, d=direction: self._select_direction(d)
            )
            self._directions_layout.addWidget(tab_btn)

        self._render_lessons_for_direction()
        self._stack.setCurrentWidget(self._lesson_select_screen)

    def _select_direction(self, direction: LearningDirection) -> None:
        self._selected_direction = direction
        self._open_lesson_selection()

    def _render_lessons_for_direction(self) -> None:
        clear_layout(self._courses_layout)
        clear_layout(self._lessons_layout)
        if self._current_child is None or self._selected_direction is None:
            return

        available_ids = {
            lesson.id
            for lesson in self._catalog.get_available_lessons(self._current_child)
        }
        for course in self._selected_direction.courses:
            course_chip = QLabel(f"{course.title} ({course.recommended_age} лет)")
            course_chip.setStyleSheet(
                "background: #fef3c7; color: #92400e; padding: 6px 12px; "
                "border-radius: 10px; font-weight: 700;"
            )
            self._courses_layout.addWidget(course_chip)

            for index, lesson in enumerate(course.lessons, 1):
                if lesson.id not in available_ids:
                    continue
                btn = QPushButton()
                btn.setProperty("kind", "card")
                btn.setFixedSize(230, 190)
                card_layout = QVBoxLayout(btn)
                card_layout.setContentsMargins(14, 14, 14, 14)
                card_layout.setSpacing(8)

                num_label = QLabel(f"Занятие {index}")
                num_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
                num_label.setStyleSheet(
                    "font-size: 16px; font-weight: 800; color: #8a5a00;"
                )
                num_label.setAttribute(
                    Qt.WidgetAttribute.WA_TransparentForMouseEvents, True
                )

                title_label = QLabel(lesson.title)
                title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
                title_label.setWordWrap(True)
                title_label.setStyleSheet(
                    "font-size: 16px; font-weight: 700; color: #1f2937;"
                )
                title_label.setAttribute(
                    Qt.WidgetAttribute.WA_TransparentForMouseEvents, True
                )

                status_label = QLabel("[Доступно]")
                status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
                status_label.setStyleSheet(
                    "font-size: 14px; font-weight: 700; color: #16a34a;"
                )
                status_label.setAttribute(
                    Qt.WidgetAttribute.WA_TransparentForMouseEvents, True
                )

                card_layout.addWidget(num_label)
                card_layout.addWidget(title_label, stretch=1)
                card_layout.addWidget(status_label)

                btn.clicked.connect(
                    lambda _=False, lid=lesson.id: self.select_lesson(lid)
                )
                self._lessons_layout.addWidget(btn)

    def _on_result_next_clicked(self) -> None:
        if self._last_award is not None:
            dialog = NewAwardDialog(self._last_award, self)
            dialog.exec()
            self._last_award = None
        self._open_lesson_selection()

    def _check_limit_on_timer(self) -> None:
        if self._current_child and self._control.check_limit(self._current_child):
            if self._current_session:
                self._runner.finish_lesson(self._current_session)
            self._show_rest_screen()

    def closeEvent(self, event: QCloseEvent) -> None:
        self._audio_player.stop()
        if not self._switching_window:
            QApplication.quit()
        event.accept()
