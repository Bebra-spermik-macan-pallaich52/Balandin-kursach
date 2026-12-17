from datetime import datetime

from pydantic import BaseModel, ConfigDict

from .base import StatusCode


class StatusEvent(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    from_status_code: StatusCode | None
    to_status_code: StatusCode
    changed_by_id: int
    changed_at: datetime
