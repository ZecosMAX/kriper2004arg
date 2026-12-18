# taskqueue.py
"""
Fire-and-forget background task queue with callback notification.

    from taskqueue import enqueue

    def work(): return 42
    def done(result, error):
        if error: print("boom:", error)
        else:     print("got:", result)

    enqueue(work, done)          # zero-arg task
"""
from __future__ import annotations

import atexit
import logging
import queue
import threading
from dataclasses import dataclass
from typing import Any, Callable, Optional

__all__ = ["TaskQueue", "TaskQueueError", "enqueue", "submit", "shutdown", "join"]

log = logging.getLogger(__name__)

Callback = Callable[[Any, Optional[BaseException]], None]


class TaskQueueError(RuntimeError):
    """Raised when you enqueue work onto a queue that has been shut down."""


@dataclass
class _Task:
    fn: Callable[[], Any]
    callback: Optional[Callback]


class TaskQueue:
    """A pool of worker threads pulling from an internal queue."""

    def __init__(self, workers: int = 2, maxsize: int = 0, name: str = "taskqueue"):
        if workers < 1:
            raise ValueError("workers must be >= 1")
        self._name = name
        self._queue: "queue.Queue[Optional[_Task]]" = queue.Queue(maxsize=maxsize)
        self._shutdown_lock = threading.Lock()
        self._is_shutdown = False
        self._workers = [
            threading.Thread(target=self._worker_loop, name=f"{name}-{i}", daemon=True)
            for i in range(workers)
        ]
        for w in self._workers:
            w.start()

    # ---- worker side ----------------------------------------------------

    def _worker_loop(self) -> None:
        while True:
            task = self._queue.get()
            try:
                if task is None:            # sentinel → exit
                    return
                self._run_task(task)
            finally:
                self._queue.task_done()

    def _run_task(self, task: _Task) -> None:
        result: Any = None
        exc: Optional[BaseException] = None
        try:
            result = task.fn()
        except BaseException as e:          # noqa: BLE001 — deliberately broad
            exc = e
            log.exception("Task in %s raised; passing error to callback", self._name)

        cb = task.callback
        if cb is not None:
            try:
                cb(result, exc)
            except BaseException:
                log.exception("Callback in %s raised; swallowing", self._name)

    # ---- caller side ----------------------------------------------------

    def enqueue(self, fn: Callable[[], Any], callback: Optional[Callback] = None) -> None:
        """Schedule ``fn()``. Callback receives ``(result, error)``; ``error`` is
        ``None`` on success. Callback runs on a worker thread — keep it quick."""
        if self._is_shutdown:
            raise TaskQueueError("queue has been shut down")
        self._queue.put(_Task(fn, callback))

    def submit(self, fn: Callable[..., Any], *args,
               callback: Optional[Callback] = None, **kwargs) -> None:
        """Convenience: ``enqueue`` a call with arguments bound."""
        self.enqueue(lambda: fn(*args, **kwargs), callback)

    def join(self) -> None:
        """Block until all enqueued tasks (and their callbacks) have completed."""
        self._queue.join()

    def shutdown(self, wait: bool = True) -> None:
        with self._shutdown_lock:
            if self._is_shutdown:
                return
            self._is_shutdown = True
        for _ in self._workers:
            self._queue.put(None)
        if wait:
            for w in self._workers:
                w.join()

    def __enter__(self) -> "TaskQueue":
        return self

    def __exit__(self, *exc_info) -> None:
        self.shutdown(wait=True)


# ---- module-level default instance ---------------------------------------

_default: Optional[TaskQueue] = None
_default_lock = threading.Lock()


def _get_default() -> TaskQueue:
    global _default
    if _default is None:
        with _default_lock:
            if _default is None:
                _default = TaskQueue(name="default-taskqueue")
                atexit.register(_default.shutdown, wait=True)
    return _default


def enqueue(fn: Callable[[], Any], callback: Optional[Callback] = None) -> None:
    _get_default().enqueue(fn, callback)


def submit(fn: Callable[..., Any], *args,
           callback: Optional[Callback] = None, **kwargs) -> None:
    _get_default().submit(fn, *args, callback=callback, **kwargs)


def join() -> None:
    _get_default().join()


def shutdown(wait: bool = True) -> None:
    global _default
    with _default_lock:
        q, _default = _default, None
    if q is not None:
        q.shutdown(wait=wait)