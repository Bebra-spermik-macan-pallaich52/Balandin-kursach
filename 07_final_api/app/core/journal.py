from datetime import datetime, timezone

from app.models import TaskStatusHistory


def record_status(session, task, previous_status, changed_by_id):
    if task.status_code == "done":
        task.completed_at = datetime.now(timezone.utc)
        task.completed_by_id = changed_by_id
    else:
        task.completed_at = None
        task.completed_by_id = None
    session.add(
        TaskStatusHistory(
            task=task,
            from_status_code=previous_status,
            to_status_code=task.status_code,
            changed_by_id=changed_by_id,
        )
    )
