from __future__ import annotations

import sys

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication

from sovenok.logic.services import (
    Assessment,
    AwardSystem,
    ContentCatalog,
    ContentEditor,
    LessonRunner,
    ParentalControl,
    ProfileManager,
)
from sovenok.storage.storage import Storage
from sovenok.ui.child_interface import ChildInterface
from sovenok.ui.methodologist_interface import MethodologistInterface
from sovenok.ui.parent_interface import ParentInterface


class Application:
    """UML: Приложение <<main>> <<injector>>."""

    def __init__(self) -> None:
        self._qt_app: QApplication | None = None
        self._start_window: ChildInterface | None = None
        self._storage: Storage | None = None

    def main(self) -> int:
        """UML: +main()."""
        self._qt_app = QApplication(sys.argv)
        self._apply_light_theme(self._qt_app)
        self._start_window = self._build_components()
        if self._storage is not None:
            self._qt_app.aboutToQuit.connect(self._storage.persist)
        self._start_window.show_profile_selection()
        self._start_window.show()
        return self._qt_app.exec()

    @staticmethod
    def _apply_light_theme(qt_app: QApplication) -> None:
        """Фиксирует светлую тему Fusion, чтобы системная тёмная тема не ломала виджеты."""
        qt_app.setStyle("Fusion")
        palette = QPalette()
        palette.setColor(QPalette.ColorRole.Window, QColor("#f3f5f9"))
        palette.setColor(QPalette.ColorRole.WindowText, QColor("#1f2937"))
        palette.setColor(QPalette.ColorRole.Base, QColor("#ffffff"))
        palette.setColor(QPalette.ColorRole.AlternateBase, QColor("#f8fafc"))
        palette.setColor(QPalette.ColorRole.Text, QColor("#1f2937"))
        palette.setColor(QPalette.ColorRole.Button, QColor("#ffffff"))
        palette.setColor(QPalette.ColorRole.ButtonText, QColor("#1f2937"))
        palette.setColor(QPalette.ColorRole.Highlight, QColor("#3b82f6"))
        palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#ffffff"))
        qt_app.setPalette(palette)

    def _build_components(self) -> ChildInterface:
        """UML: #собратьКомпоненты()."""
        storage = Storage("sovenok.db")
        self._storage = storage

        profiles = ProfileManager(storage)
        control = ParentalControl(storage)
        catalog = ContentCatalog(storage)
        editor = ContentEditor(storage)
        assessment = Assessment(storage)
        awards = AwardSystem(storage)
        runner = LessonRunner(storage, catalog, assessment, awards)

        parent_ui = ParentInterface(profiles, control, catalog)
        methodologist_ui = MethodologistInterface(editor, catalog)
        child_ui = ChildInterface(
            profiles=profiles,
            control=control,
            catalog=catalog,
            runner=runner,
            parent_section=parent_ui,
            methodologist_workspace=methodologist_ui,
        )

        parent_ui.returned_to_children.connect(
            lambda: self._show_child_window(child_ui)
        )
        methodologist_ui.returned_to_children.connect(
            lambda: self._show_child_window(child_ui)
        )
        return child_ui

    @staticmethod
    def _show_child_window(child_ui: ChildInterface) -> None:
        child_ui.show_profile_selection()
        child_ui.show()
        child_ui.raise_()
        child_ui.activateWindow()


if __name__ == "__main__":
    app = Application()
    raise SystemExit(app.main())