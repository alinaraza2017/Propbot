"""Business rules of bid tasks and in-app alerts (FR-17.1-FR-17.4, Figure 3.53)."""

import asyncio
import uuid
from datetime import UTC, datetime, timedelta

import pytest

from app.core.errors import ConflictError, ValidationFailedError
from app.core.local_time import LocalTime
from app.domain.notification import Notification
from app.domain.notification_event import NotificationEvent
from app.domain.task import Task
from app.domain.task_due_date_policy import TaskDueDatePolicy
from app.domain.task_status import TaskStatus
from app.infrastructure.daily_job_runner import DailyJobRunner

NOW = datetime(2026, 1, 1, 9, 0, tzinfo=UTC)
WINDOW = timedelta(days=2)


def _task(due_in: timedelta = timedelta(days=10)) -> Task:
    return Task.create(uuid.uuid4(), "Bid security", NOW + due_in)


def test_checklist_item_task_is_due_the_offset_before_closing_fr_17_1():
    """FR-17.1: a checklist-item task is due 14 days (configured) before the closing date."""
    closing = NOW + timedelta(days=30)
    assert TaskDueDatePolicy(14).checklist_item_due_date(closing, NOW) == closing - timedelta(days=14)


def test_passed_due_date_moves_to_midpoint_between_now_and_closing_fr_17_1():
    """FR-17.1 business rule: a computed due date already passed is set to the midpoint of now and closing."""
    closing = NOW + timedelta(days=10)
    assert TaskDueDatePolicy(14).checklist_item_due_date(closing, NOW) == NOW + timedelta(days=5)


def test_offset_is_configurable_ops_5_fr_17_1():
    """OPS-5, FR-17.1: the offset comes from configuration."""
    closing = NOW + timedelta(days=30)
    assert TaskDueDatePolicy(7).checklist_item_due_date(closing, NOW) == closing - timedelta(days=7)


def test_new_task_is_pending_and_needs_a_title_fr_17_2():
    """FR-17.2: a new task starts Pending; an empty title is refused."""
    assert _task().status == TaskStatus.PENDING
    with pytest.raises(ValidationFailedError):
        Task.create(uuid.uuid4(), "  ", NOW)


def test_status_follows_figure_3_53_fr_17_2():
    """FR-17.2: Pending -> In progress -> Complete; skipping, going back or setting Overdue by hand is refused."""
    task = _task()
    with pytest.raises(ConflictError):
        task.update_status(TaskStatus.OVERDUE)
    assert task.update_status(TaskStatus.IN_PROGRESS) == TaskStatus.PENDING
    task.update_status(TaskStatus.COMPLETE)
    with pytest.raises(ConflictError):
        task.update_status(TaskStatus.PENDING)


def test_assign_returns_previous_assignee_fr_17_2():
    """FR-17.2: a task is assigned to at most one user and can be unassigned."""
    task, first, second = _task(), uuid.uuid4(), uuid.uuid4()
    assert task.assign_to(first) is None
    assert task.assign_to(second) == first
    assert task.assign_to(None) == second


def test_open_past_due_task_is_overdue_fr_17_3():
    """FR-17.3: an incomplete task whose due date has passed is overdue; a complete one is not."""
    task = _task(timedelta(days=-1))
    assert task.is_overdue(NOW)
    task.update_status(TaskStatus.IN_PROGRESS)
    task.update_status(TaskStatus.COMPLETE)
    assert not task.is_overdue(NOW)


def test_daily_check_marks_overdue_once_fr_17_4():
    """FR-17.4: the daily check moves a past-due task to Overdue once, so the overdue alert is sent once."""
    task = _task(timedelta(hours=-1))
    assert task.mark_overdue(NOW)
    assert task.status == TaskStatus.OVERDUE
    assert not task.mark_overdue(NOW + timedelta(days=1))
    assert not _task().mark_overdue(NOW)


def test_overdue_task_can_be_completed_or_rescheduled_to_pending_fr_17_2():
    """FR-17.2, Figure 3.53: a later due date returns an overdue task to Pending; completing ends it."""
    task = _task(timedelta(hours=-1))
    task.mark_overdue(NOW)
    task.change_due_date(NOW + timedelta(days=3), NOW)
    assert task.status == TaskStatus.PENDING
    task.mark_overdue(NOW + timedelta(days=4))
    task.update_status(TaskStatus.COMPLETE)
    with pytest.raises(ConflictError):
        task.change_due_date(NOW + timedelta(days=9), NOW)


def test_deadline_alert_is_sent_once_per_due_date_fr_17_4():
    """FR-17.4: a task within the alert window gets one deadline alert; a new due date gets a new one."""
    task = _task(timedelta(days=1))
    assert not _task(timedelta(days=5)).mark_deadline_alerted(NOW, WINDOW)
    assert task.mark_deadline_alerted(NOW, WINDOW)
    assert not task.mark_deadline_alerted(NOW, WINDOW)
    task.change_due_date(NOW + timedelta(days=2), NOW)
    assert task.mark_deadline_alerted(NOW + timedelta(hours=1), WINDOW)


def test_alert_carries_only_event_project_and_link_fr_17_4_sec_12():
    """FR-17.4, SEC-12: an alert holds the event type, the project and a link, and starts unread."""
    task = _task()
    alert = Notification.send(uuid.uuid4(), task.project_id, NotificationEvent.TASK_OVERDUE, task.link)
    assert (alert.event_type, alert.link, alert.is_read) == (
        "task_overdue",
        f"/projects/{task.project_id}/tasks",
        False,
    )
    alert.mark_read()
    assert alert.is_read


def test_dates_without_time_zone_are_local_tender_time():
    """FR-17.2, FR-1.9: a date typed without a time zone is read in the configured local time zone."""
    typed = datetime(2026, 3, 1, 17, 0)
    assert LocalTime("Asia/Karachi").aware(typed).utcoffset() == timedelta(hours=5)
    assert LocalTime("Asia/Karachi").aware(NOW) == NOW


def test_daily_job_runner_keeps_running_after_a_failed_run_fr_17_4():
    """FR-17.4: the scheduled check runs at start-up and again after a failure."""
    runs: list[int] = []

    def job() -> None:
        runs.append(1)
        if len(runs) == 1:
            raise RuntimeError("database not reachable")

    async def run_twice() -> None:
        task = asyncio.create_task(DailyJobRunner(job, 0.01).run_forever())
        while len(runs) < 2:
            await asyncio.sleep(0.01)
        task.cancel()

    asyncio.run(run_twice())
    assert len(runs) >= 2
