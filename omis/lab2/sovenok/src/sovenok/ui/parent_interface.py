from __future__ import annotations

from datetime import date
from typing import Optional

from PySide6.QtCore import QDate, Qt, Signal
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QCheckBox,
    QComboBox,
    QDateEdit,
    QDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QProgressBar,
    QPushButton,
    QSlider,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from sovenok.data.models import Child, LearningDirection, Parent, Report
from sovenok.logic.services import ContentCatalog, ParentalControl, ProfileManager
from sovenok.ui.styles import ADULT_STYLE, clear_layout


class NewChildProfileDialog(QDialog):
    """Модальное окно «Новый профиль ребёнка» (Рисунок 25)."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("🦉 Совёнок — Новый профиль ребёнка")
        self.setFixedSize(480, 340)
        self.setStyleSheet(ADULT_STYLE)

        self._selected_age: int = 4
        self._selected_avatar: str = "🐰"
        self._age_buttons: dict[int, QPushButton] = {}
        self._avatar_buttons: dict[str, QPushButton] = {}

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)

        title = QLabel("Новый профиль ребёнка")
        title.setStyleSheet("font-size: 20px; font-weight: 700;")
        layout.addWidget(title)

        layout.addWidget(QLabel("Имя"))
        self._name_input = QLineEdit()
        self._name_input.setPlaceholderText("Введите имя ребёнка")
        layout.addWidget(self._name_input)

        layout.addWidget(QLabel("Возраст"))
        age_row = QHBoxLayout()
        for age in range(4, 9):
            btn = QPushButton(str(age))
            btn.clicked.connect(lambda _checked=False, a=age: self._select_age(a))
            self._age_buttons[age] = btn
            age_row.addWidget(btn)
        layout.addLayout(age_row)

        layout.addWidget(QLabel("Аватар"))
        avatar_row = QHBoxLayout()
        for avatar_emoji in ("🦊", "🐻", "🐰", "🐼", "🐸", "🐱"):
            btn = QPushButton(avatar_emoji)
            btn.setStyleSheet("font-size: 22px; padding: 6px 10px;")
            btn.clicked.connect(
                lambda _checked=False, av=avatar_emoji: self._select_avatar(av)
            )
            self._avatar_buttons[avatar_emoji] = btn
            avatar_row.addWidget(btn)
        layout.addLayout(avatar_row)

        self._error_label = QLabel("")
        self._error_label.setStyleSheet("color: #dc2626; font-size: 13px;")
        layout.addWidget(self._error_label)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        cancel_btn = QPushButton("Отмена")
        cancel_btn.clicked.connect(self.reject)
        create_btn = QPushButton("Создать")
        create_btn.setProperty("kind", "success")
        create_btn.clicked.connect(self._on_create)
        btn_row.addWidget(cancel_btn)
        btn_row.addWidget(create_btn)
        layout.addLayout(btn_row)

        self._select_age(4)
        self._select_avatar("🐰")

    def _select_age(self, age: int) -> None:
        self._selected_age = age
        for a, btn in self._age_buttons.items():
            btn.setProperty("kind", "primary" if a == age else "")
            btn.style().unpolish(btn)
            btn.style().polish(btn)

    def _select_avatar(self, avatar: str) -> None:
        self._selected_avatar = avatar
        for av, btn in self._avatar_buttons.items():
            btn.setProperty("kind", "primary" if av == avatar else "")
            btn.style().unpolish(btn)
            btn.style().polish(btn)

    def _on_create(self) -> None:
        if not self._name_input.text().strip():
            self._error_label.setText("Введите имя ребёнка.")
            return
        self.accept()

    def get_values(self) -> tuple[str, int, str]:
        return (
            self._name_input.text().strip(),
            self._selected_age,
            self._selected_avatar,
        )


class ParentInterface(QMainWindow):
    """UML: ИнтерфейсРодителя <<UI>> (Рисунки 22–27, 35)."""

    returned_to_children = Signal()

    def __init__(
        self,
        profiles: ProfileManager,
        control: ParentalControl,
        catalog: ContentCatalog,
    ) -> None:
        super().__init__()
        self._profiles = profiles
        self._control = control
        self._catalog = catalog

        self._current_parent: Optional[Parent] = None
        self._selected_child: Optional[Child] = None
        self._direction_checkboxes: list[tuple[LearningDirection, QCheckBox]] = []
        self._switching_window: bool = False

        self.setWindowTitle("🦉 Совёнок — Родительский раздел")
        self.resize(1060, 700)

        root = QWidget()
        root.setObjectName("AdultRoot")
        root.setStyleSheet(ADULT_STYLE)
        self.setCentralWidget(root)

        main_layout = QVBoxLayout(root)
        main_layout.setContentsMargins(0, 0, 0, 0)

        self._stack = QStackedWidget()
        main_layout.addWidget(self._stack)

        self._login_screen = self._build_login_screen()
        self._register_screen = self._build_register_screen()
        self._children_screen = self._build_children_screen()
        self._settings_screen = self._build_settings_screen()
        self._report_screen = self._build_report_screen()

        for screen in (
            self._login_screen,
            self._register_screen,
            self._children_screen,
            self._settings_screen,
            self._report_screen,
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

    # ---- Экран 1: Вход в родительский раздел (Рисунок 22) ----

    def _build_login_screen(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)

        to_children_btn = QPushButton("К детям")
        to_children_btn.clicked.connect(self._on_return_to_children)
        layout.addWidget(self._build_header("🦉 Родительский раздел", to_children_btn))

        center = QVBoxLayout()
        center.setAlignment(Qt.AlignmentFlag.AlignCenter)

        card = QFrame()
        card.setProperty("card", True)
        card.setFixedWidth(420)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(28, 28, 28, 28)
        card_layout.setSpacing(10)

        title = QLabel("Вход")
        title.setStyleSheet("font-size: 22px; font-weight: 700;")
        subtitle = QLabel("Раздел защищён паролем (демо: ivanova.mama / 1234)")
        subtitle.setStyleSheet("color: #6b7280; font-size: 13px;")

        self._login_input = QLineEdit("ivanova.mama")
        self._password_input = QLineEdit("1234")
        self._password_input.setEchoMode(QLineEdit.EchoMode.Password)

        self._login_error_label = QLabel("")
        self._login_error_label.setStyleSheet("color: #dc2626; font-size: 13px;")

        actions = QHBoxLayout()
        login_btn = QPushButton("Войти")
        login_btn.setProperty("kind", "primary")
        login_btn.clicked.connect(
            lambda: self.login(self._login_input.text(), self._password_input.text())
        )
        reg_link_btn = QPushButton("Регистрация")
        reg_link_btn.clicked.connect(self._open_registration)
        actions.addWidget(login_btn)
        actions.addStretch()
        actions.addWidget(reg_link_btn)

        card_layout.addWidget(title)
        card_layout.addWidget(subtitle)
        card_layout.addWidget(QLabel("Логин"))
        card_layout.addWidget(self._login_input)
        card_layout.addWidget(QLabel("Пароль"))
        card_layout.addWidget(self._password_input)
        card_layout.addWidget(self._login_error_label)
        card_layout.addSpacing(8)
        card_layout.addLayout(actions)

        center.addWidget(card)
        layout.addLayout(center, stretch=1)
        return page

    # ---- Экран 2: Регистрация (Рисунок 23) ----

    def _build_register_screen(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)

        back_btn = QPushButton("Назад")
        back_btn.clicked.connect(self.open)
        layout.addWidget(self._build_header("🦉 Родительский раздел", back_btn))

        center = QVBoxLayout()
        center.setAlignment(Qt.AlignmentFlag.AlignCenter)

        card = QFrame()
        card.setProperty("card", True)
        card.setFixedWidth(420)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(28, 28, 28, 28)
        card_layout.setSpacing(10)

        title = QLabel("Новая учётная запись")
        title.setStyleSheet("font-size: 22px; font-weight: 700;")

        self._reg_login_input = QLineEdit()
        self._reg_password_input = QLineEdit()
        self._reg_password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self._reg_repeat_input = QLineEdit()
        self._reg_repeat_input.setEchoMode(QLineEdit.EchoMode.Password)

        self._reg_error_label = QLabel("")
        self._reg_error_label.setStyleSheet("color: #dc2626; font-size: 13px;")

        submit_btn = QPushButton("Зарегистрироваться")
        submit_btn.setProperty("kind", "primary")
        submit_btn.clicked.connect(self._on_register_clicked)

        card_layout.addWidget(title)
        card_layout.addWidget(QLabel("Логин"))
        card_layout.addWidget(self._reg_login_input)
        card_layout.addWidget(QLabel("Пароль"))
        card_layout.addWidget(self._reg_password_input)
        card_layout.addWidget(QLabel("Повтор пароля"))
        card_layout.addWidget(self._reg_repeat_input)
        card_layout.addWidget(self._reg_error_label)
        card_layout.addSpacing(8)
        card_layout.addWidget(submit_btn)

        center.addWidget(card)
        layout.addLayout(center, stretch=1)
        return page

    # ---- Экран 3: Мои дети (Рисунок 24) ----

    def _build_children_screen(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)

        right_box = QWidget()
        right_layout = QHBoxLayout(right_box)
        right_layout.setContentsMargins(0, 0, 0, 0)
        self._parent_login_badge = QLabel("")
        self._parent_login_badge.setStyleSheet("color: #6b7280; font-size: 14px;")
        logout_btn = QPushButton("Выйти")
        logout_btn.clicked.connect(self._on_return_to_children)
        right_layout.addWidget(self._parent_login_badge)
        right_layout.addWidget(logout_btn)

        layout.addWidget(self._build_header("🦉 Мои дети", right_box))

        body = QVBoxLayout()
        body.setContentsMargins(28, 22, 28, 22)
        body.setSpacing(14)

        self._children_list_layout = QVBoxLayout()
        self._children_list_layout.setSpacing(12)
        body.addLayout(self._children_list_layout)

        add_child_btn = QPushButton("+ Добавить ребёнка")
        add_child_btn.setProperty("kind", "success")
        add_child_btn.clicked.connect(self._open_new_child_dialog)
        body.addWidget(add_child_btn, alignment=Qt.AlignmentFlag.AlignLeft)
        body.addStretch()

        layout.addLayout(body, stretch=1)
        return page

    # ---- Экран 4: Настройки родительского контроля (Рисунок 26) ----

    def _build_settings_screen(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)

        back_btn = QPushButton("Назад")
        back_btn.clicked.connect(self._show_children_screen)
        layout.addWidget(
            self._build_header("🦉 Настройки родительского контроля", back_btn)
        )

        body = QVBoxLayout()
        body.setContentsMargins(28, 22, 28, 22)
        body.setSpacing(18)

        columns = QHBoxLayout()
        columns.setSpacing(20)

        left_card = QFrame()
        left_card.setProperty("card", True)
        left_layout = QVBoxLayout(left_card)
        left_layout.setContentsMargins(22, 22, 22, 22)
        left_layout.setSpacing(12)

        left_layout.addWidget(QLabel("Ребёнок"))
        self._settings_child_label = QLabel("")
        self._settings_child_label.setMinimumWidth(340)
        self._settings_child_label.setMinimumHeight(40)
        self._settings_child_label.setStyleSheet(
            "background: #ffffff; border: 1px solid #cbd5e1; border-radius: 8px; "
            "padding: 8px 12px; font-weight: 600; font-size: 15px;"
        )
        left_layout.addWidget(self._settings_child_label)

        left_layout.addSpacing(12)
        left_layout.addWidget(QLabel("Дневной лимит экранного времени"))

        slider_row = QHBoxLayout()
        self._limit_slider = QSlider(Qt.Orientation.Horizontal)
        self._limit_slider.setRange(10, 90)
        self._limit_slider.setSingleStep(5)
        self._limit_value_label = QLabel("30 мин")
        self._limit_value_label.setStyleSheet("font-size: 18px; font-weight: 700;")
        self._limit_slider.valueChanged.connect(
            lambda value: self._limit_value_label.setText(f"{value} мин")
        )
        slider_row.addWidget(self._limit_slider, stretch=1)
        slider_row.addWidget(self._limit_value_label)
        left_layout.addLayout(slider_row)

        hint = QLabel("от 10 до 90 минут в день")
        hint.setStyleSheet("color: #6b7280; font-size: 13px;")
        left_layout.addWidget(hint)
        left_layout.addStretch()

        right_card = QFrame()
        right_card.setProperty("card", True)
        right_layout = QVBoxLayout(right_card)
        right_layout.setContentsMargins(22, 22, 22, 22)
        right_layout.setSpacing(10)
        right_layout.addWidget(QLabel("Доступные направления обучения"))

        self._directions_box = QVBoxLayout()
        self._directions_box.setSpacing(8)
        right_layout.addLayout(self._directions_box)
        right_layout.addStretch()

        columns.addWidget(left_card, stretch=3)
        columns.addWidget(right_card, stretch=2)
        body.addLayout(columns)

        save_btn = QPushButton("Сохранить")
        save_btn.setProperty("kind", "primary")
        save_btn.clicked.connect(self._on_save_settings_clicked)
        body.addWidget(save_btn, alignment=Qt.AlignmentFlag.AlignLeft)
        body.addStretch()

        layout.addLayout(body, stretch=1)
        return page

    # ---- Экран 5: Отчёт об успехах (Рисунок 27) ----

    def _build_report_screen(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)

        right_box = QWidget()
        right_layout = QHBoxLayout(right_box)
        right_layout.setContentsMargins(0, 0, 0, 0)
        to_settings_btn = QPushButton("Настроить контроль")
        to_settings_btn.clicked.connect(self._open_settings_from_report)
        back_btn = QPushButton("Назад")
        back_btn.clicked.connect(self._show_children_screen)
        right_layout.addWidget(to_settings_btn)
        right_layout.addWidget(back_btn)

        layout.addWidget(self._build_header("🦉 Отчёт об успехах", right_box))

        body = QVBoxLayout()
        body.setContentsMargins(28, 18, 28, 22)
        body.setSpacing(14)

        filter_card = QFrame()
        filter_card.setProperty("card", True)
        filter_layout = QHBoxLayout(filter_card)
        filter_layout.setContentsMargins(16, 12, 16, 12)
        filter_layout.setSpacing(12)

        self._report_child_combo = QComboBox()
        self._report_child_combo.setMinimumWidth(240)
        self._report_start_edit = QDateEdit()
        self._report_start_edit.setMinimumWidth(140)
        self._report_start_edit.setCalendarPopup(True)
        self._report_start_edit.setDate(QDate.currentDate().addMonths(-1))
        self._report_end_edit = QDateEdit()
        self._report_end_edit.setMinimumWidth(140)
        self._report_end_edit.setCalendarPopup(True)
        self._report_end_edit.setDate(QDate.currentDate())

        build_btn = QPushButton("Сформировать")
        build_btn.setProperty("kind", "primary")
        build_btn.clicked.connect(self._on_build_report_clicked)

        filter_layout.addWidget(QLabel("Ребёнок:"))
        filter_layout.addWidget(self._report_child_combo)
        filter_layout.addWidget(QLabel("Начало периода:"))
        filter_layout.addWidget(self._report_start_edit)
        filter_layout.addWidget(QLabel("Конец периода:"))
        filter_layout.addWidget(self._report_end_edit)
        filter_layout.addWidget(build_btn)
        filter_layout.addStretch()
        body.addWidget(filter_card)

        metrics_row = QHBoxLayout()
        metrics_row.setSpacing(14)
        self._metric_lessons = self._create_metric_card("Пройдено занятий", "0")
        self._metric_time = self._create_metric_card("Затрачено времени", "0 мин")
        self._metric_awards = self._create_metric_card("Получено наград", "0")
        metrics_row.addWidget(self._metric_lessons[0])
        metrics_row.addWidget(self._metric_time[0])
        metrics_row.addWidget(self._metric_awards[0])
        body.addLayout(metrics_row)

        details_row = QHBoxLayout()
        details_row.setSpacing(14)

        bars_card = QFrame()
        bars_card.setProperty("card", True)
        bars_outer = QVBoxLayout(bars_card)
        bars_outer.setContentsMargins(18, 16, 18, 16)
        bars_title = QLabel("Доля верных ответов по направлениям")
        bars_title.setStyleSheet("font-weight: 700; font-size: 15px;")
        bars_outer.addWidget(bars_title)
        self._report_bars_layout = QVBoxLayout()
        self._report_bars_layout.setSpacing(10)
        bars_outer.addLayout(self._report_bars_layout)
        bars_outer.addStretch()

        awards_card = QFrame()
        awards_card.setProperty("card", True)
        awards_outer = QVBoxLayout(awards_card)
        awards_outer.setContentsMargins(18, 16, 18, 16)
        awards_title = QLabel("Полученные награды")
        awards_title.setStyleSheet("font-weight: 700; font-size: 15px;")
        awards_outer.addWidget(awards_title)

        self._awards_table = QTableWidget(0, 2)
        self._awards_table.setHorizontalHeaderLabels(["Награда", "Дата"])
        self._awards_table.verticalHeader().setVisible(False)
        self._awards_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._awards_table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        header = self._awards_table.horizontalHeader()
        header.setStretchLastSection(False)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        awards_outer.addWidget(self._awards_table)

        details_row.addWidget(bars_card, stretch=3)
        details_row.addWidget(awards_card, stretch=2)
        body.addLayout(details_row, stretch=1)

        layout.addLayout(body, stretch=1)
        return page

    def _create_metric_card(
        self, caption: str, initial_value: str
    ) -> tuple[QFrame, QLabel]:
        card = QFrame()
        card.setProperty("card", True)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 14, 18, 14)
        cap_label = QLabel(caption)
        cap_label.setStyleSheet("color: #6b7280; font-size: 13px;")
        val_label = QLabel(initial_value)
        val_label.setStyleSheet("font-size: 28px; font-weight: 800;")
        layout.addWidget(cap_label)
        layout.addWidget(val_label)
        return card, val_label

    # ---- Методы по базовой диаграмме классов ----

    def open_window(self) -> None:
        self.open()
        self.show()
        self.raise_()
        self.activateWindow()

    def open(self) -> None:
        """UML: +открыть()."""
        self._login_error_label.clear()
        self.setWindowTitle("🦉 Совёнок — Вход в родительский раздел")
        self._stack.setCurrentWidget(self._login_screen)

    def register(self, login: str, password: str) -> None:
        """UML: +зарегистрироваться(логин: str, пароль: str)."""
        parent = self._profiles.register_parent(login, password)
        self._current_parent = parent
        self._show_children_screen()

    def login(self, login: str, password: str) -> None:
        """UML: +войти(логин: str, пароль: str)."""
        parent = self._profiles.login_as_parent(login.strip(), password)
        if parent is None:
            self._login_error_label.setText("Неверный логин или пароль.")
            return
        self._current_parent = parent
        self._login_error_label.clear()
        self._show_children_screen()

    def create_child_profile(self, name: str, age: int, avatar: str) -> None:
        """UML: +создатьПрофильРебёнка(имя: str, возраст: int, аватар: str)."""
        if self._current_parent is None:
            return
        self._profiles.create_child_profile(self._current_parent, name, age, avatar)
        self._show_children_screen()

    def update_settings(
        self, child: Child, limit: int, directions: list[LearningDirection]
    ) -> None:
        """UML: +изменитьНастройки(ребёнок, лимит, направления)."""
        self._control.update_settings(child, limit, directions)
        self._show_children_screen()

    def request_report(self, child: Child, start: date, end: date) -> None:
        """UML: +запроситьОтчёт(ребёнок: Ребёнок, начало: date, конец: date)."""
        report = self._control.build_report(child, start, end)
        self._show_report(report)

    def _show_report(self, report: Report) -> None:
        """UML: -показатьОтчёт(отчёт: Отчёт)."""
        self.setWindowTitle("🦉 Совёнок — Отчёт об успехах")
        self._metric_lessons[1].setText(str(report.completed_lessons))
        hours = report.spent_minutes // 60
        mins = report.spent_minutes % 60
        time_text = f"{hours} ч {mins} мин" if hours > 0 else f"{mins} мин"
        self._metric_time[1].setText(time_text)
        self._metric_awards[1].setText(str(len(report.awards)))

        clear_layout(self._report_bars_layout)
        for direction_name, ratio in report.accuracy_by_direction.items():
            percent = int(round(ratio * 100))
            row_header = QHBoxLayout()
            row_header.addWidget(QLabel(direction_name))
            row_header.addStretch()
            pct_label = QLabel(f"{percent}%")
            pct_label.setStyleSheet("font-weight: 700;")
            row_header.addWidget(pct_label)
            self._report_bars_layout.addLayout(row_header)

            bar = QProgressBar()
            bar.setRange(0, 100)
            bar.setValue(percent)
            bar.setTextVisible(False)
            bar.setFixedHeight(12)
            self._report_bars_layout.addWidget(bar)

        award_icons = {
            "Юный математик": "🏅",
            "Книголюб": "📚",
            "Натуралист": "🌱",
        }
        award_dates = (
            self._control.get_award_dates(report.child)
            if report.child is not None
            else {}
        )

        self._awards_table.setRowCount(len(report.awards))
        for row_idx, award in enumerate(report.awards):
            icon = award_icons.get(award.title, "🏅")
            grant_date = award_dates.get(award.id)
            date_text = grant_date.strftime("%d.%m.%Y") if grant_date else "-"

            title_item = QTableWidgetItem(f"{icon} {award.title}")
            date_item = QTableWidgetItem(date_text)
            date_item.setTextAlignment(
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
            )

            self._awards_table.setItem(row_idx, 0, title_item)
            self._awards_table.setItem(row_idx, 1, date_item)

    # ---- Внутренние переходы между экранами ----

    def _open_registration(self) -> None:
        self._reg_error_label.clear()
        self._reg_login_input.clear()
        self._reg_password_input.clear()
        self._reg_repeat_input.clear()
        self.setWindowTitle("🦉 Совёнок — Регистрация")
        self._stack.setCurrentWidget(self._register_screen)

    def _on_register_clicked(self) -> None:
        login = self._reg_login_input.text().strip()
        pwd = self._reg_password_input.text()
        repeat = self._reg_repeat_input.text()
        if not login or not pwd:
            self._reg_error_label.setText("Заполните логин и пароль.")
            return
        if pwd != repeat:
            self._reg_error_label.setText("Пароли не совпадают.")
            return
        if self._profiles.login_as_parent(login, pwd) is not None:
            self._reg_error_label.setText(
                "Пользователь с таким логином уже существует."
            )
            return
        self.register(login, pwd)

    def _show_children_screen(self) -> None:
        self.setWindowTitle("🦉 Совёнок — Мои дети")
        if self._current_parent:
            self._parent_login_badge.setText(self._current_parent.login)

        clear_layout(self._children_list_layout)
        all_directions = self._catalog.get_directions()
        children = self._get_current_parent_children()

        for child in children:
            settings = self._control.get_settings(child)
            card = QFrame()
            card.setProperty("card", True)
            row = QHBoxLayout(card)
            row.setContentsMargins(20, 16, 20, 16)
            row.setSpacing(14)

            info_col = QVBoxLayout()
            name_label = QLabel(f"{child.avatar} {child.name}")
            name_label.setStyleSheet("font-size: 18px; font-weight: 700;")
            meta = QLabel(
                f"{child.age} лет  |  лимит {settings.daily_time_limit} мин в день  |  "
                f"доступно {len(settings.available_directions)} направления из {len(all_directions)}"
            )
            meta.setStyleSheet("color: #6b7280; font-size: 14px;")
            info_col.addWidget(name_label)
            info_col.addWidget(meta)

            settings_btn = QPushButton("Настройки")
            settings_btn.clicked.connect(
                lambda _checked=False, c=child: self._open_settings_screen(c)
            )
            report_btn = QPushButton("Отчёт")
            report_btn.setProperty("kind", "primary")
            report_btn.clicked.connect(
                lambda _checked=False, c=child: self._open_report_screen(c)
            )

            row.addLayout(info_col, stretch=1)
            row.addWidget(settings_btn)
            row.addWidget(report_btn)
            self._children_list_layout.addWidget(card)

        self._stack.setCurrentWidget(self._children_screen)

    def _open_new_child_dialog(self) -> None:
        dialog = NewChildProfileDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            name, age, avatar = dialog.get_values()
            self.create_child_profile(name, age, avatar)

    def _open_settings_screen(self, child: Child) -> None:
        self._selected_child = child
        self.setWindowTitle("🦉 Совёнок — Настройки родительского контроля")
        self._settings_child_label.setText(
            f"{child.name} ({child.avatar}), {child.age} лет"
        )

        settings = self._control.get_settings(child)
        self._limit_slider.setValue(settings.daily_time_limit)
        self._limit_value_label.setText(f"{settings.daily_time_limit} мин")

        clear_layout(self._directions_box)
        self._direction_checkboxes.clear()
        enabled_ids = {d.id for d in settings.available_directions}
        for direction in self._catalog.get_directions():
            cb = QCheckBox(direction.title)
            cb.setChecked(direction.id in enabled_ids)
            self._direction_checkboxes.append((direction, cb))
            self._directions_box.addWidget(cb)

        self._stack.setCurrentWidget(self._settings_screen)

    def _on_save_settings_clicked(self) -> None:
        if self._selected_child is None:
            return
        selected_dirs = [d for d, cb in self._direction_checkboxes if cb.isChecked()]
        self.update_settings(
            self._selected_child, self._limit_slider.value(), selected_dirs
        )

    def _open_report_screen(self, child: Child) -> None:
        self._selected_child = child
        self._report_child_combo.clear()
        children = self._get_current_parent_children()
        selected_idx = 0
        for idx, item in enumerate(children):
            self._report_child_combo.addItem(f"{item.avatar} {item.name}", item)
            if item.id == child.id:
                selected_idx = idx
        self._report_child_combo.setCurrentIndex(selected_idx)
        self._stack.setCurrentWidget(self._report_screen)
        self._on_build_report_clicked()

    def _on_build_report_clicked(self) -> None:
        child = self._report_child_combo.currentData()
        if child is None:
            return
        self._selected_child = child
        start_qdate = self._report_start_edit.date()
        end_qdate = self._report_end_edit.date()
        start_dt = date(start_qdate.year(), start_qdate.month(), start_qdate.day())
        end_dt = date(end_qdate.year(), end_qdate.month(), end_qdate.day())
        self.request_report(child, start_dt, end_dt)

    def _open_settings_from_report(self) -> None:
        if self._selected_child is not None:
            self._open_settings_screen(self._selected_child)

    def _on_return_to_children(self) -> None:
        self.returned_to_children.emit()
        self._switching_window = True
        self.hide()
        self._switching_window = False

    def _get_current_parent_children(self) -> list[Child]:
        if self._current_parent is None:
            return []
        return list(self._current_parent.children)

    def closeEvent(self, event: QCloseEvent) -> None:
        if not self._switching_window:
            QApplication.quit()
        event.accept()
