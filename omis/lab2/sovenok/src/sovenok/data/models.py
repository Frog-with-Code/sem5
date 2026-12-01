from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Optional


@dataclass
class Parent:
    """<<data>> Родитель."""

    id: int
    login: str
    password: str
    children: list[Child] = field(default_factory=list)


@dataclass
class LearningDirection:
    """<<data>> НаправлениеОбучения."""

    id: int
    title: str
    courses: list[Course] = field(default_factory=list)


@dataclass
class ParentalControlSettings:
    """<<data>> НастройкиРодительскогоКонтроля."""

    id: int
    daily_time_limit: int
    available_directions: list[LearningDirection] = field(default_factory=list)


@dataclass
class ChildProgress:
    """<<data>> ПрогрессРебёнка."""

    id: int
    total_stars: int = 0
    completed_lessons: int = 0


@dataclass
class Award:
    """<<data>> Награда."""

    id: int
    title: str
    required_stars: int


@dataclass
class Child:
    """<<data>> Ребёнок."""

    id: int
    name: str
    age: int
    avatar: str
    settings: Optional[ParentalControlSettings] = None
    progress: Optional[ChildProgress] = None
    awards: list[Award] = field(default_factory=list)


@dataclass
class AwardGrant:
    """<<data>> ПолучениеНаграды (ассоциативный класс Ребёнок - Награда)."""

    grant_date: date
    child: Optional[Child] = None
    award: Optional[Award] = None


@dataclass
class Report:
    """<<data>> Отчёт."""

    id: int
    period_start: date
    period_end: date
    completed_lessons: int
    accuracy_by_direction: dict[str, float]
    spent_minutes: int
    parent: Optional[Parent] = None
    child: Optional[Child] = None
    awards: list[Award] = field(default_factory=list)


@dataclass
class Methodologist:
    """<<data>> ПедагогМетодист."""

    id: int
    name: str


@dataclass
class MediaResource:
    """<<data>> Медиаресурс."""

    id: int
    file_path: str
    resource_type: str


@dataclass
class Task:
    """<<data>> Задание."""

    id: int
    task_type: str
    prompt: str
    answer_options: list[str]
    correct_answer: str
    media_resources: list[MediaResource] = field(default_factory=list)


@dataclass
class Lesson:
    """<<data>> Занятие."""

    id: int
    title: str
    is_published: bool = False
    tasks: list[Task] = field(default_factory=list)


@dataclass
class Course:
    """<<data>> Курс."""

    id: int
    title: str
    recommended_age: int
    created_date: date
    author: Optional[Methodologist] = None
    lessons: list[Lesson] = field(default_factory=list)


@dataclass
class ChildAnswer:
    """<<data>> ОтветРебёнка."""

    attempt_number: int
    selected_option: str
    is_correct: bool
    task: Optional[Task] = None


@dataclass
class LessonResult:
    """<<data>> РезультатЗанятия."""

    id: int
    correct_answers: int
    stars: int
    progress: Optional[ChildProgress] = None


@dataclass
class LessonSession:
    """<<data>> СессияЗанятия."""

    id: int
    start_time: datetime
    end_time: Optional[datetime] = None
    child: Optional[Child] = None
    lesson: Optional[Lesson] = None
    answers: list[ChildAnswer] = field(default_factory=list)
    result: Optional[LessonResult] = None