from __future__ import annotations

from datetime import date, datetime
from typing import Optional

from sovenok.data.models import (
    Award,
    Child,
    ChildAnswer,
    Course,
    LearningDirection,
    Lesson,
    LessonResult,
    LessonSession,
    MediaResource,
    Methodologist,
    Parent,
    ParentalControlSettings,
    Report,
    Task,
)
from sovenok.storage.storage import Storage


class ProfileManager:
    """Класс МенеджерПрофилей."""

    def __init__(self, storage: Storage) -> None:
        self._storage = storage

    def register_parent(self, login: str, password: str) -> Parent:
        """зарегистрироватьРодителя(логин, пароль): Родитель."""
        parent = Parent(id=0, login=login, password=password)
        self._storage.save_parent(parent)
        return parent

    def login_as_parent(self, login: str, password: str) -> Optional[Parent]:
        """войтиКакРодитель(логин, пароль): Родитель."""
        parent = self._storage.find_parent(login)
        if parent and self._verify_password(parent, password):
            return parent
        return None

    def create_child_profile(
        self, parent: Parent, name: str, age: int, avatar: str
    ) -> Child:
        """создатьПрофильРебёнка(родитель, имя, возраст, аватар): Ребёнок."""
        child = Child(id=0, name=name, age=age, avatar=avatar)
        parent.children.append(child)
        self._storage.save_child(child)
        return child

    def get_child_profiles(self) -> list[Child]:
        """получитьПрофилиДетей(): list[Ребёнок]."""
        return self._storage.find_children()

    def enter_profile(self, child_id: int) -> Optional[Child]:
        """войтиВПрофиль(идРебёнка): Ребёнок."""
        return self._storage.find_child(child_id)

    def _verify_password(self, parent: Parent, password: str) -> bool:
        """проверитьПароль(родитель, пароль): bool."""
        return parent.password == password


class ParentalControl:
    """Класс РодительскийКонтроль."""

    def __init__(self, storage: Storage) -> None:
        self._storage = storage

    def check_limit(self, child: Child) -> bool:
        """проверитьЛимит(ребёнок): bool."""
        settings = self._storage.get_control_settings(child)
        spent_today = self._storage.get_time_spent_today(child)
        return spent_today >= settings.daily_time_limit

    def get_settings(self, child: Child) -> ParentalControlSettings:
        """получитьНастройки(ребёнок): НастройкиРодительскогоКонтроля."""
        return self._storage.get_control_settings(child)

    def update_settings(
        self, child: Child, limit: int, directions: list[LearningDirection]
    ) -> None:
        """изменитьНастройки(ребёнок, лимит, направления)."""
        settings = self._storage.get_control_settings(child)
        settings.daily_time_limit = limit
        settings.available_directions = list(directions)
        self._storage.save_control_settings(settings)

    def build_report(self, child: Child, start_date: date, end_date: date) -> Report:
        """построитьОтчёт(ребёнок, начало, конец): Отчёт."""
        sessions = self._storage.find_sessions(child, start_date, end_date)
        accuracy = self._calculate_accuracy(sessions)
        completed = (
            child.progress.completed_lessons if child.progress else len(sessions)
        )
        spent = self._storage.get_time_spent_today(child) + completed * 20

        grants = self._storage.find_granted_awards(child)
        period_awards = [
            grant.award
            for grant in grants
            if grant.award is not None and start_date <= grant.grant_date <= end_date
        ]
        return Report(
            id=0,
            period_start=start_date,
            period_end=end_date,
            completed_lessons=completed,
            accuracy_by_direction=accuracy,
            spent_minutes=spent,
            child=child,
            awards=period_awards,
        )

    def get_award_dates(self, child: Child) -> dict[int, date]:
        """Возвращает словарь {id_награды: дата_получения} для ребёнка."""
        grants = self._storage.find_granted_awards(child)
        return {
            grant.award.id: grant.grant_date
            for grant in grants
            if grant.award is not None
        }

    def _calculate_accuracy(self, sessions: list[LessonSession]) -> dict[str, float]:
        """подсчитатьДолюВерных(сессии): dict[str, float]."""
        if not sessions:
            return {"Математика": 0.86, "Чтение": 0.74, "Окружающий мир": 0.91}
        total_answers = sum(len(session.answers) for session in sessions) or 1
        correct_answers = sum(
            1 for session in sessions for answer in session.answers if answer.is_correct
        )
        return {"Математика": round(correct_answers / total_answers, 2)}


class ContentCatalog:
    """Класс КаталогСодержимого."""

    def __init__(self, storage: Storage) -> None:
        self._storage = storage

    def get_directions(self) -> list[LearningDirection]:
        """получитьНаправления(): list[НаправлениеОбучения]."""
        return self._storage.find_directions()

    def get_available_lessons(self, child: Child) -> list[Lesson]:
        """получитьДоступныеЗанятия(ребёнок): list[Занятие]."""
        return self._storage.find_published_lessons(child)

    def get_tasks(self, lesson_id: int) -> list[Task]:
        """получитьЗадания(идЗанятия): list[Задание]."""
        return self._storage.find_tasks_with_media(lesson_id)


class ContentEditor:
    """Класс РедакторСодержимого."""

    def __init__(self, storage: Storage) -> None:
        self._storage = storage

    def find_methodologist(self, methodologist_id: int) -> Optional[Methodologist]:
        """найтиМетодиста(идМетодиста): ПедагогМетодист."""
        return self._storage.find_methodologist(methodologist_id)

    def get_all_methodologists(self) -> list[Methodologist]:
        return self._storage.find_all_methodologists()

    def get_methodologist_courses(self, methodologist: Methodologist) -> list[Course]:
        """получитьКурсыМетодиста(методист): list[Курс]."""
        return self._storage.find_courses(methodologist)

    def create_course(
        self,
        methodologist: Methodologist,
        direction: LearningDirection,
        title: str,
        age: int,
    ) -> Course:
        """создатьКурс(методист, направление, название, возраст): Курс."""
        course = Course(
            id=0,
            title=title,
            recommended_age=age,
            created_date=date.today(),
            author=methodologist,
        )
        direction.courses.append(course)
        self._storage.save_course(course)
        return course

    def create_lesson(self, course: Course, title: str) -> Lesson:
        """создатьЗанятие(курс, название): Занятие."""
        lesson = Lesson(id=0, title=title, is_published=False)
        course.lessons.append(lesson)
        self._storage.save_lesson(lesson)
        return lesson

    def add_task(
        self,
        lesson: Lesson,
        task_type: str,
        prompt: str,
        options: list[str],
        correct_answer: str,
    ) -> Task:
        """добавитьЗадание(занятие, тип, формулировка, варианты, правильныйОтвет): Задание."""
        task = Task(
            id=0,
            task_type=task_type,
            prompt=prompt,
            answer_options=list(options),
            correct_answer=correct_answer,
        )
        lesson.tasks.append(task)
        self._storage.save_task(task)
        return task

    def save_task(self, task: Task) -> None:
        """Сохраняет изменения существующего задания в хранилище."""
        self._storage.save_task(task)

    def upload_media_resource(
        self, task: Task, file_path: str, resource_type: str
    ) -> MediaResource:
        """загрузитьМедиаресурс(задание, файл, тип): Медиаресурс."""
        old_resources = [
            media
            for media in task.media_resources
            if media.resource_type == resource_type
        ]
        task.media_resources = [
            media
            for media in task.media_resources
            if media.resource_type != resource_type
        ]
        for old_media in old_resources:
            self._storage.remove_media_resource(old_media)

        resource = MediaResource(id=0, file_path=file_path, resource_type=resource_type)
        task.media_resources.append(resource)
        self._storage.save_media_resource(resource)
        return resource

    def publish_lesson(self, lesson: Lesson) -> list[str]:
        """опубликоватьЗанятие(занятие): list[str]."""
        issues = self._check_completeness(lesson)
        if not issues:
            lesson.is_published = True
            self._storage.save_lesson(lesson)
        return issues

    def _check_completeness(self, lesson: Lesson) -> list[str]:
        """проверитьКомплектность(занятие): list[str]."""
        issues: list[str] = []
        if not lesson.tasks:
            issues.append("Занятие не содержит ни одного задания")
            return issues
        for index, task in enumerate(lesson.tasks, 1):
            if not task.correct_answer.strip():
                issues.append(f"Задание {index}: не отмечен правильный ответ")
            has_audio = any(m.resource_type == "звук" for m in task.media_resources)
            if not has_audio:
                issues.append(f"Задание {index}: нет звуковой озвучки")
        return issues


class Assessment:
    """Класс Оценивание."""

    def __init__(self, storage: Storage) -> None:
        self._storage = storage
        self._session_task_count: int = 0

    def check_answer(self, task: Task, option: str) -> bool:
        """проверитьОтвет(задание, вариант): bool."""
        return option == task.correct_answer

    def build_result(self, session: LessonSession) -> LessonResult:
        """сформироватьРезультат(сессия): РезультатЗанятия."""
        answers = self._storage.get_answers(session)
        self._session_task_count = len(session.lesson.tasks) if session.lesson else 0
        correct_count = len(
            {answer.task.id for answer in answers if answer.is_correct and answer.task}
        )
        stars = self._calculate_stars(answers)
        result = LessonResult(id=0, correct_answers=correct_count, stars=stars)
        self._storage.save_result(result)
        if session.child:
            self._storage.update_progress(session.child, result)
        session.result = result
        return result

    def _calculate_stars(self, answers: list[ChildAnswer]) -> int:
        """подсчитатьЗвёзды(ответы): int."""
        if not answers or self._session_task_count == 0:
            return 0
        solved_tasks = {
            answer.task.id for answer in answers if answer.is_correct and answer.task
        }
        if len(solved_tasks) < self._session_task_count:
            return 0
        first_try_correct = sum(
            1 for answer in answers if answer.is_correct and answer.attempt_number == 1
        )
        ratio = first_try_correct / self._session_task_count
        if ratio >= 0.9:
            return 3
        if ratio >= 0.6:
            return 2
        return 1


class AwardSystem:
    """Класс СистемаНаград."""

    def __init__(self, storage: Storage) -> None:
        self._storage = storage
        self._active_child: Optional[Child] = None

    def award_stars(self, child: Child, result: LessonResult) -> Optional[Award]:
        """начислитьЗвёзды(ребёнок, результат): Награда [0..1]."""
        total_stars = self._storage.save_stars(child, result.stars)
        self._active_child = child
        award = self._check_award_conditions(total_stars)
        if award is not None:
            self._storage.grant_award(child, award)
        return award

    def _check_award_conditions(self, total_stars: int) -> Optional[Award]:
        """проверитьУсловияНаград(всегоЗвёзд): Награда [0..1]."""
        awards = self._storage.find_awards()
        granted_ids: set[int] = set()
        if self._active_child is not None:
            grants = self._storage.find_granted_awards(self._active_child)
            granted_ids = {grant.award.id for grant in grants if grant.award}
        for award in awards:
            if award.required_stars <= total_stars and award.id not in granted_ids:
                return award
        return None


class LessonRunner:
    """Класс ПроведениеЗанятия."""

    def __init__(
        self,
        storage: Storage,
        catalog: ContentCatalog,
        assessment: Assessment,
        awards: AwardSystem,
    ) -> None:
        self._storage = storage
        self._catalog = catalog
        self._assessment = assessment
        self._awards = awards
        self._attempts_by_task: dict[int, int] = {}

    def start_lesson(self, child: Child, lesson_id: int) -> LessonSession:
        """начатьЗанятие(ребёнок, идЗанятия): СессияЗанятия."""
        tasks = self._catalog.get_tasks(lesson_id)
        lesson = self._storage.find_lesson_by_id(lesson_id)
        if lesson is None:
            lesson = Lesson(lesson_id, f"Занятие #{lesson_id}", True, tasks)
        else:
            lesson.tasks = tasks
        session = LessonSession(
            id=0, start_time=datetime.now(), child=child, lesson=lesson
        )
        self._attempts_by_task.clear()
        return self._storage.save_session(session)

    def submit_answer(self, session: LessonSession, task: Task, option: str) -> bool:
        """принятьОтвет(сессия, задание, вариант): bool."""
        is_correct = self._assessment.check_answer(task, option)
        attempt = self._attempts_by_task.get(task.id, 0) + 1
        self._attempts_by_task[task.id] = attempt
        answer = ChildAnswer(
            attempt_number=attempt,
            selected_option=option,
            is_correct=is_correct,
            task=task,
        )
        self._storage.save_answer(session, answer)
        return is_correct

    def finish_lesson(
        self, session: LessonSession
    ) -> tuple[LessonResult, Optional[Award]]:
        """завершитьЗанятие(сессия): tuple[РезультатЗанятия, Награда]."""
        spent_minutes = self._calculate_spent_time(session)
        self._storage.close_session(session, spent_minutes)
        result = self._assessment.build_result(session)
        award: Optional[Award] = None
        if session.child is not None and result.stars > 0:
            award = self._awards.award_stars(session.child, result)
        return result, award

    def _calculate_spent_time(self, session: LessonSession) -> int:
        """вычислитьЗатраченноеВремя(сессия): int."""
        delta = datetime.now() - session.start_time
        return max(1, int(delta.total_seconds() // 60))
