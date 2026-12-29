"""Workshop project content shared by course projects and practical cases."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Project:
    id: str
    title: str
    emoji: str
    level: int
    minutes: int
    skills: tuple[str, ...]
    pitch: str
    goal: str
    starter: str
    stdin: str
    expected: str
    change: str
    feature: str
    hint: str


@dataclass(frozen=True)
class TrainingCase(Project):
    target_output: str
