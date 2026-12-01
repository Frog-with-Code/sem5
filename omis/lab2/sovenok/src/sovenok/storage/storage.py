from __future__ import annotations

import json
import sqlite3
from datetime import date, datetime
from typing import Optional

from sovenok.data.models import (
    Award,
    AwardGrant,
    Child,
    ChildAnswer,
    ChildProgress,
    Course,
    LearningDirection,
    Lesson,
    LessonResult,
    LessonSession,
    MediaResource,
    Methodologist,
    Parent,
    ParentalControlSettings,
    Task,
)


class Storage:
    """Класс Хранилище (все 28 методов из base.puml + сохранение в SQLite)."""

    def __init__(self, db_file_path: str = "sovenok.db") -> None:
        self._db_file_path: str = db_file_path
        self._next_id: int = 100

        self._parents: list[Parent] = []
        self._children: list[Child] = []
        self._directions: list[LearningDirection] = []
        self._methodologists: list[Methodologist] = []
        self._courses: list[Course] = []
        self._lessons: list[Lesson] = []
        self._tasks: list[Task] = []
        self._media_resources: list[MediaResource] = []
        self._sessions: list[LessonSession] = []
        self._results: list[LessonResult] = []
        self._awards: list[Award] = []
        self._award_grants: list[AwardGrant] = []
        self._spent_today_by_child: dict[int, int] = {}

        self._init_schema()
        if not self._load_from_db():
            self._seed_demo_data()
            self.persist()

    def _generate_id(self) -> int:
        self._next_id += 1
        return self._next_id

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self._db_file_path)

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS parents (
                    id INTEGER PRIMARY KEY,
                    login TEXT NOT NULL,
                    password TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS directions (
                    id INTEGER PRIMARY KEY,
                    title TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS children (
                    id INTEGER PRIMARY KEY,
                    parent_id INTEGER,
                    name TEXT NOT NULL,
                    age INTEGER NOT NULL,
                    avatar TEXT NOT NULL,
                    settings_id INTEGER NOT NULL,
                    daily_time_limit INTEGER NOT NULL,
                    progress_id INTEGER NOT NULL,
                    total_stars INTEGER NOT NULL,
                    completed_lessons INTEGER NOT NULL,
                    spent_today INTEGER NOT NULL
                );
                CREATE TABLE IF NOT EXISTS child_directions (
                    child_id INTEGER NOT NULL,
                    direction_id INTEGER NOT NULL,
                    PRIMARY KEY (child_id, direction_id)
                );
                CREATE TABLE IF NOT EXISTS methodologists (
                    id INTEGER PRIMARY KEY,
                    name TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS courses (
                    id INTEGER PRIMARY KEY,
                    direction_id INTEGER,
                    author_id INTEGER,
                    title TEXT NOT NULL,
                    recommended_age INTEGER NOT NULL,
                    created_date TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS lessons (
                    id INTEGER PRIMARY KEY,
                    course_id INTEGER,
                    title TEXT NOT NULL,
                    is_published INTEGER NOT NULL
                );
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY,
                    lesson_id INTEGER,
                    task_type TEXT NOT NULL,
                    prompt TEXT NOT NULL,
                    answer_options TEXT NOT NULL,
                    correct_answer TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS media_resources (
                    id INTEGER PRIMARY KEY,
                    task_id INTEGER,
                    file_path TEXT NOT NULL,
                    resource_type TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS sessions (
                    id INTEGER PRIMARY KEY,
                    child_id INTEGER,
                    lesson_id INTEGER,
                    start_time TEXT NOT NULL,
                    end_time TEXT
                );
                CREATE TABLE IF NOT EXISTS answers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id INTEGER NOT NULL,
                    task_id INTEGER,
                    attempt_number INTEGER NOT NULL,
                    selected_option TEXT NOT NULL,
                    is_correct INTEGER NOT NULL
                );
                CREATE TABLE IF NOT EXISTS results (
                    id INTEGER PRIMARY KEY,
                    session_id INTEGER,
                    correct_answers INTEGER NOT NULL,
                    stars INTEGER NOT NULL
                );
                CREATE TABLE IF NOT EXISTS awards (
                    id INTEGER PRIMARY KEY,
                    title TEXT NOT NULL,
                    required_stars INTEGER NOT NULL
                );
                CREATE TABLE IF NOT EXISTS award_grants (
                    child_id INTEGER NOT NULL,
                    award_id INTEGER NOT NULL,
                    grant_date TEXT NOT NULL,
                    PRIMARY KEY (child_id, award_id)
                );
                """
            )

    def _load_from_db(self) -> bool:
        with self._connect() as conn:
            row = conn.execute("SELECT COUNT(*) FROM directions").fetchone()
            if not row or row[0] == 0:
                return False

            parents_map: dict[int, Parent] = {}
            for pid, login, password in conn.execute("SELECT id, login, password FROM parents"):
                p = Parent(pid, login, password)
                parents_map[pid] = p
                self._parents.append(p)

            directions_map: dict[int, LearningDirection] = {}
            for did, title in conn.execute("SELECT id, title FROM directions"):
                d = LearningDirection(did, title)
                directions_map[did] = d
                self._directions.append(d)

            methodologists_map: dict[int, Methodologist] = {}
            for mid, name in conn.execute("SELECT id, name FROM methodologists"):
                m = Methodologist(mid, name)
                methodologists_map[mid] = m
                self._methodologists.append(m)

            awards_map: dict[int, Award] = {}
            for aid, title, req_stars in conn.execute(
                "SELECT id, title, required_stars FROM awards"
            ):
                a = Award(aid, title, req_stars)
                awards_map[aid] = a
                self._awards.append(a)

            children_map: dict[int, Child] = {}
            for (
                cid,
                parent_id,
                name,
                age,
                avatar,
                settings_id,
                daily_limit,
                progress_id,
                total_stars,
                completed_lessons,
                spent_today,
            ) in conn.execute(
                """
                SELECT id, parent_id, name, age, avatar, settings_id, daily_time_limit,
                       progress_id, total_stars, completed_lessons, spent_today
                FROM children
                """
            ):
                settings = ParentalControlSettings(settings_id, daily_limit, [])
                progress = ChildProgress(progress_id, total_stars, completed_lessons)
                child = Child(cid, name, age, avatar, settings, progress, [])
                children_map[cid] = child
                self._children.append(child)
                self._spent_today_by_child[cid] = spent_today
                if parent_id in parents_map:
                    parents_map[parent_id].children.append(child)

            for cid, did in conn.execute("SELECT child_id, direction_id FROM child_directions"):
                if cid in children_map and did in directions_map:
                    child_settings = children_map[cid].settings
                    if child_settings is not None:
                        child_settings.available_directions.append(directions_map[did])

            courses_map: dict[int, Course] = {}
            for cid, did, author_id, title, rec_age, created_str in conn.execute(
                "SELECT id, direction_id, author_id, title, recommended_age, created_date FROM courses"
            ):
                course = Course(
                    cid,
                    title,
                    rec_age,
                    date.fromisoformat(created_str),
                    methodologists_map.get(author_id),
                    [],
                )
                courses_map[cid] = course
                self._courses.append(course)
                if did in directions_map:
                    directions_map[did].courses.append(course)

            lessons_map: dict[int, Lesson] = {}
            for lid, cid, title, is_pub in conn.execute(
                "SELECT id, course_id, title, is_published FROM lessons"
            ):
                lesson = Lesson(lid, title, bool(is_pub), [])
                lessons_map[lid] = lesson
                self._lessons.append(lesson)
                if cid in courses_map:
                    courses_map[cid].lessons.append(lesson)

            tasks_map: dict[int, Task] = {}
            for tid, lid, t_type, prompt, opts_json, correct in conn.execute(
                "SELECT id, lesson_id, task_type, prompt, answer_options, correct_answer FROM tasks"
            ):
                task = Task(tid, t_type, prompt, json.loads(opts_json), correct, [])
                tasks_map[tid] = task
                self._tasks.append(task)
                if lid in lessons_map:
                    lessons_map[lid].tasks.append(task)

            for mid, tid, fpath, rtype in conn.execute(
                "SELECT id, task_id, file_path, resource_type FROM media_resources"
            ):
                media = MediaResource(mid, fpath, rtype)
                self._media_resources.append(media)
                if tid in tasks_map:
                    tasks_map[tid].media_resources.append(media)

            sessions_map: dict[int, LessonSession] = {}
            for sid, cid, lid, start_str, end_str in conn.execute(
                "SELECT id, child_id, lesson_id, start_time, end_time FROM sessions"
            ):
                session = LessonSession(
                    sid,
                    datetime.fromisoformat(start_str),
                    datetime.fromisoformat(end_str) if end_str else None,
                    children_map.get(cid),
                    lessons_map.get(lid),
                    [],
                    None,
                )
                sessions_map[sid] = session
                self._sessions.append(session)

            for sid, tid, attempt_num, selected_opt, is_corr in conn.execute(
                "SELECT session_id, task_id, attempt_number, selected_option, is_correct FROM answers"
            ):
                if sid in sessions_map:
                    sessions_map[sid].answers.append(
                        ChildAnswer(attempt_num, selected_opt, bool(is_corr), tasks_map.get(tid))
                    )

            for rid, sid, corr_cnt, stars in conn.execute(
                "SELECT id, session_id, correct_answers, stars FROM results"
            ):
                sess = sessions_map.get(sid)
                prog = sess.child.progress if (sess and sess.child) else None
                res = LessonResult(rid, corr_cnt, stars, prog)
                self._results.append(res)
                if sess is not None:
                    sess.result = res

            for cid, aid, gdate_str in conn.execute(
                "SELECT child_id, award_id, grant_date FROM award_grants"
            ):
                child = children_map.get(cid)
                award = awards_map.get(aid)
                if child and award:
                    child.awards.append(award)
                    self._award_grants.append(
                        AwardGrant(date.fromisoformat(gdate_str), child=child, award=award)
                    )

            all_ids = (
                [p.id for p in self._parents]
                + [d.id for d in self._directions]
                + [c.id for c in self._children]
                + [m.id for m in self._methodologists]
                + [c.id for c in self._courses]
                + [l.id for l in self._lessons]
                + [t.id for t in self._tasks]
                + [m.id for m in self._media_resources]
                + [s.id for s in self._sessions]
                + [r.id for r in self._results]
                + [a.id for a in self._awards]
            )
            self._next_id = max(all_ids, default=100) + 1
            return True

    def persist(self) -> None:
        """Сохраняет актуальное состояние всех сущностей в SQLite."""
        child_to_parent: dict[int, int] = {
            c.id: p.id for p in self._parents for c in p.children
        }
        course_to_dir: dict[int, int] = {
            c.id: d.id for d in self._directions for c in d.courses
        }
        lesson_to_course: dict[int, int] = {
            l.id: c.id for c in self._courses for l in c.lessons
        }
        task_to_lesson: dict[int, int] = {
            t.id: l.id for l in self._lessons for t in l.tasks
        }
        media_to_task: dict[int, int] = {
            m.id: t.id for t in self._tasks for m in t.media_resources
        }
        result_to_session: dict[int, int] = {
            s.result.id: s.id for s in self._sessions if s.result is not None
        }

        with self._connect() as conn:
            for table in (
                "award_grants",
                "results",
                "answers",
                "sessions",
                "media_resources",
                "tasks",
                "lessons",
                "courses",
                "methodologists",
                "child_directions",
                "children",
                "awards",
                "directions",
                "parents",
            ):
                conn.execute(f"DELETE FROM {table}")

            conn.executemany(
                "INSERT INTO parents (id, login, password) VALUES (?, ?, ?)",
                [(p.id, p.login, p.password) for p in self._parents],
            )
            conn.executemany(
                "INSERT INTO directions (id, title) VALUES (?, ?)",
                [(d.id, d.title) for d in self._directions],
            )
            conn.executemany(
                "INSERT INTO awards (id, title, required_stars) VALUES (?, ?, ?)",
                [(a.id, a.title, a.required_stars) for a in self._awards],
            )
            conn.executemany(
                "INSERT INTO methodologists (id, name) VALUES (?, ?)",
                [(m.id, m.name) for m in self._methodologists],
            )

            for child in self._children:
                settings = child.settings or ParentalControlSettings(self._generate_id(), 30, [])
                progress = child.progress or ChildProgress(self._generate_id(), 0, 0)
                conn.execute(
                    """
                    INSERT INTO children (
                        id, parent_id, name, age, avatar, settings_id, daily_time_limit,
                        progress_id, total_stars, completed_lessons, spent_today
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        child.id,
                        child_to_parent.get(child.id),
                        child.name,
                        child.age,
                        child.avatar,
                        settings.id,
                        settings.daily_time_limit,
                        progress.id,
                        progress.total_stars,
                        progress.completed_lessons,
                        self._spent_today_by_child.get(child.id, 0),
                    ),
                )
                for direction in settings.available_directions:
                    conn.execute(
                        "INSERT OR IGNORE INTO child_directions (child_id, direction_id) VALUES (?, ?)",
                        (child.id, direction.id),
                    )

            conn.executemany(
                """
                INSERT INTO courses (id, direction_id, author_id, title, recommended_age, created_date)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        c.id,
                        course_to_dir.get(c.id),
                        c.author.id if c.author else None,
                        c.title,
                        c.recommended_age,
                        c.created_date.isoformat(),
                    )
                    for c in self._courses
                ],
            )
            conn.executemany(
                "INSERT INTO lessons (id, course_id, title, is_published) VALUES (?, ?, ?, ?)",
                [
                    (l.id, lesson_to_course.get(l.id), l.title, int(l.is_published))
                    for l in self._lessons
                ],
            )
            conn.executemany(
                """
                INSERT INTO tasks (id, lesson_id, task_type, prompt, answer_options, correct_answer)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        t.id,
                        task_to_lesson.get(t.id),
                        t.task_type,
                        t.prompt,
                        json.dumps(t.answer_options, ensure_ascii=False),
                        t.correct_answer,
                    )
                    for t in self._tasks
                ],
            )

            all_media: dict[int, MediaResource] = {m.id: m for m in self._media_resources}
            for t in self._tasks:
                for m in t.media_resources:
                    all_media[m.id] = m
            conn.executemany(
                "INSERT INTO media_resources (id, task_id, file_path, resource_type) VALUES (?, ?, ?, ?)",
                [
                    (m.id, media_to_task.get(m.id), m.file_path, m.resource_type)
                    for m in all_media.values()
                ],
            )

            conn.executemany(
                "INSERT INTO sessions (id, child_id, lesson_id, start_time, end_time) VALUES (?, ?, ?, ?, ?)",
                [
                    (
                        s.id,
                        s.child.id if s.child else None,
                        s.lesson.id if s.lesson else None,
                        s.start_time.isoformat(),
                        s.end_time.isoformat() if s.end_time else None,
                    )
                    for s in self._sessions
                ],
            )
            for s in self._sessions:
                conn.executemany(
                    """
                    INSERT INTO answers (session_id, task_id, attempt_number, selected_option, is_correct)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    [
                        (
                            s.id,
                            a.task.id if a.task else None,
                            a.attempt_number,
                            a.selected_option,
                            int(a.is_correct),
                        )
                        for a in s.answers
                    ],
                )

            conn.executemany(
                "INSERT INTO results (id, session_id, correct_answers, stars) VALUES (?, ?, ?, ?)",
                [
                    (r.id, result_to_session.get(r.id), r.correct_answers, r.stars)
                    for r in self._results
                ],
            )
            conn.executemany(
                "INSERT OR IGNORE INTO award_grants (child_id, award_id, grant_date) VALUES (?, ?, ?)",
                [
                    (g.child.id, g.award.id, g.grant_date.isoformat())
                    for g in self._award_grants
                    if g.child and g.award
                ],
            )

    def remove_media_resource(self, media_resource: MediaResource) -> None:
        if media_resource in self._media_resources:
            self._media_resources.remove(media_resource)

    def _seed_demo_data(self) -> None:
        math_dir = LearningDirection(1, "Математика")
        reading_dir = LearningDirection(2, "Чтение")
        world_dir = LearningDirection(3, "Окружающий мир")
        logic_dir = LearningDirection(4, "Логика")
        self._directions = [math_dir, reading_dir, world_dir, logic_dir]

        methodologist_1 = Methodologist(1, "Иванова Анна Петровна")
        methodologist_2 = Methodologist(2, "Петров Сергей Николаевич")
        self._methodologists = [methodologist_1, methodologist_2]

        award_1 = Award(1, "Юный математик", 50)
        award_2 = Award(2, "Книголюб", 80)
        award_3 = Award(3, "Натуралист", 120)
        self._awards = [award_1, award_2, award_3]

        task_1 = Task(
            1,
            "Выбор картинки",
            "Сколько яблок на картинке?",
            ["3", "4", "5"],
            "4",
            [MediaResource(1, "🍎 🍎 🍎 🍎", "изображение"), MediaResource(2, "apples_4.mp3", "звук")],
        )
        task_2 = Task(
            2,
            "Выбор картинки",
            "Сколько звёзд на картинке?",
            ["2", "3", "4"],
            "3",
            [MediaResource(3, "⭐ ⭐ ⭐", "изображение"), MediaResource(4, "stars_3.mp3", "звук")],
        )
        task_3 = Task(
            3,
            "Выбор картинки",
            "Сколько мячей на картинке?",
            ["1", "2", "3"],
            "2",
            [MediaResource(5, "⚽ ⚽", "изображение"), MediaResource(6, "balls_2.mp3", "звук")],
        )
        lesson_1 = Lesson(1, "Считаем яблоки", True, [task_1, task_2, task_3])

        task_4 = Task(
            4,
            "Выбор картинки",
            "Какое число больше: 5 или 3?",
            ["3", "5"],
            "5",
            [MediaResource(7, "5️⃣  ❓  3️⃣", "изображение"), MediaResource(8, "more.mp3", "звук")],
        )
        lesson_2 = Lesson(2, "Больше или меньше", True, [task_4])

        task_5 = Task(
            5,
            "Выбор картинки",
            "Сколько яблок? (6)",
            ["5", "6", "7"],
            "6",
            [MediaResource(9, "🍎 🍎 🍎 🍎 🍎 🍎", "изображение"), MediaResource(10, "apples_6.mp3", "звук")],
        )
        task_6 = Task(
            6,
            "Выбор картинки",
            "Найди цифру 7",
            ["6", "7", "8"],
            "",
            [MediaResource(11, "6️⃣  7️⃣  8️⃣", "изображение"), MediaResource(12, "digit_7.mp3", "звук")],
        )
        task_7 = Task(
            7,
            "Выбор картинки",
            "Сколько звёзд? (8)",
            ["7", "8", "9"],
            "8",
            [MediaResource(13, "⭐ ⭐ ⭐ ⭐ ⭐ ⭐ ⭐ ⭐", "изображение"), MediaResource(14, "stars_8.mp3", "звук")],
        )
        task_8 = Task(
            8,
            "Выбор картинки",
            "Сколько рыбок в аквариуме?",
            ["7", "8", "9", "10"],
            "9",
            [MediaResource(15, "🐟 🐟 🐟 🐟 🐟 🐟 🐟 🐟 🐟", "изображение")],
        )
        lesson_3 = Lesson(3, "Цифры от 6 до 10", False, [task_5, task_6, task_7, task_8])

        task_9 = Task(
            9,
            "Выбор картинки",
            "Сколько пальцев на двух руках?",
            ["8", "9", "10"],
            "10",
            [MediaResource(16, "🖐️ 🖐️", "изображение"), MediaResource(17, "hands.mp3", "звук")],
        )
        lesson_4 = Lesson(4, "Считаем до 10", True, [task_9])

        task_10 = Task(
            10,
            "Выбор картинки",
            "Какое слово начинается на букву А?",
            ["Арбуз", "Кот", "Дом"],
            "Арбуз",
            [MediaResource(18, "🍉  🐱  🏠", "изображение"), MediaResource(19, "letter_a.mp3", "звук")],
        )
        lesson_5 = Lesson(5, "Буква А", True, [task_10])

        task_11 = Task(
            11,
            "Выбор картинки",
            "Кто говорит «мяу»?",
            ["Собака", "Кошка", "Корова"],
            "Кошка",
            [MediaResource(20, "🐶  🐱  🐮", "изображение"), MediaResource(21, "animals.mp3", "звук")],
        )
        lesson_6 = Lesson(6, "Домашние животные", True, [task_11])

        course_1 = Course(
            1, "Счёт до 10", 5, date(2026, 9, 1), methodologist_1, [lesson_1, lesson_2, lesson_3, lesson_4]
        )
        course_2 = Course(2, "Сложение", 6, date(2026, 9, 5), methodologist_1, [])
        course_3 = Course(3, "Буквы и звуки", 5, date(2026, 9, 10), methodologist_1, [lesson_5])
        course_4 = Course(4, "Животные рядом", 5, date(2026, 9, 12), methodologist_2, [lesson_6])

        math_dir.courses.extend([course_1, course_2])
        reading_dir.courses.append(course_3)
        world_dir.courses.append(course_4)

        self._courses = [course_1, course_2, course_3, course_4]
        self._lessons = [lesson_1, lesson_2, lesson_3, lesson_4, lesson_5, lesson_6]
        self._tasks = [
            task_1, task_2, task_3, task_4, task_5, task_6, task_7, task_8, task_9, task_10, task_11
        ]
        self._media_resources = [m for t in self._tasks for m in t.media_resources]

        masha = Child(
            1,
            "Маша",
            5,
            "🦊",
            ParentalControlSettings(1, 30, [math_dir, reading_dir, world_dir]),
            ChildProgress(1, 48, 18),
            [],
        )
        artem = Child(
            2,
            "Артём",
            7,
            "🐻",
            ParentalControlSettings(2, 45, [math_dir, reading_dir, world_dir]),
            ChildProgress(2, 32, 11),
            [],
        )
        sonya = Child(
            3,
            "Соня",
            4,
            "🐰",
            ParentalControlSettings(3, 30, [math_dir, world_dir]),
            ChildProgress(3, 12, 4),
            [],
        )
        self._children = [masha, artem, sonya]
        self._spent_today_by_child = {1: 10, 2: 5, 3: 30}

        parent = Parent(1, "ivanova.mama", "1234", [masha, artem, sonya])
        self._parents = [parent]

    # --- 28 методов класса Хранилище из base.puml ---

    def find_parent(self, login: str) -> Optional[Parent]:
        return next((item for item in self._parents if item.login == login), None)

    def save_parent(self, parent: Parent) -> None:
        if parent.id == 0:
            parent.id = self._generate_id()
        if parent not in self._parents:
            self._parents.append(parent)
        self.persist()

    def find_child(self, child_id: int) -> Optional[Child]:
        return next((item for item in self._children if item.id == child_id), None)

    def find_children(self) -> list[Child]:
        return list(self._children)

    def save_child(self, child: Child) -> None:
        if child.id == 0:
            child.id = self._generate_id()
        if child.settings is None:
            child.settings = ParentalControlSettings(
                self._generate_id(), 30, list(self._directions[:3])
            )
        if child.progress is None:
            child.progress = ChildProgress(self._generate_id(), 0, 0)
        if child not in self._children:
            self._children.append(child)
            self._spent_today_by_child.setdefault(child.id, 0)
        self.persist()

    def get_control_settings(self, child: Child) -> ParentalControlSettings:
        if child.settings is None:
            child.settings = ParentalControlSettings(
                self._generate_id(), 30, list(self._directions)
            )
        return child.settings

    def save_control_settings(self, settings: ParentalControlSettings) -> None:
        for child in self._children:
            if child.settings and child.settings.id == settings.id:
                child.settings = settings
        self.persist()

    def get_time_spent_today(self, child: Child) -> int:
        return self._spent_today_by_child.get(child.id, 0)

    def find_sessions(
        self, child: Child, start_date: date, end_date: date
    ) -> list[LessonSession]:
        return [
            session
            for session in self._sessions
            if session.child is child
            and start_date <= session.start_time.date() <= end_date
        ]

    def find_directions(self) -> list[LearningDirection]:
        return list(self._directions)

    def find_published_lessons(self, child: Child) -> list[Lesson]:
        settings = self.get_control_settings(child)
        allowed_ids = {direction.id for direction in settings.available_directions}
        result: list[Lesson] = []
        for direction in self._directions:
            if direction.id not in allowed_ids:
                continue
            for course in direction.courses:
                for lesson in course.lessons:
                    if lesson.is_published:
                        result.append(lesson)
        return result

    def find_tasks_with_media(self, lesson_id: int) -> list[Task]:
        lesson = next((item for item in self._lessons if item.id == lesson_id), None)
        return list(lesson.tasks) if lesson else []

    def find_methodologist(self, methodologist_id: int) -> Optional[Methodologist]:
        return next(
            (item for item in self._methodologists if item.id == methodologist_id), None
        )

    def find_courses(self, methodologist: Methodologist) -> list[Course]:
        return [
            course
            for course in self._courses
            if course.author and course.author.id == methodologist.id
        ]

    def save_course(self, course: Course) -> None:
        if course.id == 0:
            course.id = self._generate_id()
        if course not in self._courses:
            self._courses.append(course)
        self.persist()

    def save_lesson(self, lesson: Lesson) -> None:
        if lesson.id == 0:
            lesson.id = self._generate_id()
        if lesson not in self._lessons:
            self._lessons.append(lesson)
        self.persist()

    def save_task(self, task: Task) -> None:
        if task.id == 0:
            task.id = self._generate_id()
        if task not in self._tasks:
            self._tasks.append(task)
        self.persist()

    def save_media_resource(self, media_resource: MediaResource) -> None:
        if media_resource.id == 0:
            media_resource.id = self._generate_id()
        if media_resource not in self._media_resources:
            self._media_resources.append(media_resource)
        self.persist()

    def save_session(self, session: LessonSession) -> LessonSession:
        if session.id == 0:
            session.id = self._generate_id()
        if session not in self._sessions:
            self._sessions.append(session)
        self.persist()
        return session

    def save_answer(self, session: LessonSession, answer: ChildAnswer) -> None:
        session.answers.append(answer)
        self.persist()

    def close_session(self, session: LessonSession, spent_minutes: int) -> None:
        session.end_time = datetime.now()
        if session.child:
            child_id = session.child.id
            current = self._spent_today_by_child.get(child_id, 0)
            self._spent_today_by_child[child_id] = current + max(0, spent_minutes)
        self.persist()

    def get_answers(self, session: LessonSession) -> list[ChildAnswer]:
        return list(session.answers)

    def save_result(self, result: LessonResult) -> None:
        if result.id == 0:
            result.id = self._generate_id()
        if result not in self._results:
            self._results.append(result)
        self.persist()

    def update_progress(self, child: Child, result: LessonResult) -> ChildProgress:
        if child.progress is None:
            child.progress = ChildProgress(self._generate_id(), 0, 0)
        if result.stars > 0:
            child.progress.completed_lessons += 1
        result.progress = child.progress
        self.persist()
        return child.progress

    def save_stars(self, child: Child, stars: int) -> int:
        if child.progress is None:
            child.progress = ChildProgress(self._generate_id(), 0, 0)
        child.progress.total_stars += stars
        self.persist()
        return child.progress.total_stars

    def find_awards(self) -> list[Award]:
        return list(self._awards)

    def find_granted_awards(self, child: Child) -> list[AwardGrant]:
        return [grant for grant in self._award_grants if grant.child is child]

    def grant_award(self, child: Child, award: Award) -> Award:
        if award not in child.awards:
            child.awards.append(award)
            self._award_grants.append(AwardGrant(date.today(), child=child, award=award))
            self.persist()
        return award

    def find_all_methodologists(self) -> list[Methodologist]:
        return list(self._methodologists)

    def find_lesson_by_id(self, lesson_id: int) -> Optional[Lesson]:
        return next((item for item in self._lessons if item.id == lesson_id), None)