"""OS scheduler project: shared core (process model, generator, algorithms, metrics)."""
from .process import Process, Segment
from .algorithms import fcfs, sjf, priority, round_robin, ALGORITHMS, multilevel_queue, QueueLevel, DEFAULT_LEVELS, queue_of
from .metrics import evaluate, Result
from . import extensions  # registers the extra algorithms in ALGORITHMS
from .extensions import hrrn, priority_aging, mlfq
from .generator import generate_processes, read_input_file, write_process_file, load_processes, validate_processes
