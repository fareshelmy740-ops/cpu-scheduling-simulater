from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class Process:
    """One process. Times are floats because the generator can produce decimals."""
    pid: int
    arrival: float
    burst: float
    priority: int = 0      # greater number = higher priority (project assumption)


@dataclass(frozen=True)
class Segment:
    """One block of the Gantt chart. pid is None while the CPU is idle."""
    pid: Optional[int]
    start: float
    end: float
