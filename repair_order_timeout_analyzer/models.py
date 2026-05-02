from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Optional


class OrderStatus(Enum):
    COMPLETED = "已完成"
    PENDING = "未完成"
    IN_PROGRESS = "处理中"


@dataclass
class RepairOrder:
    order_id: str
    reporter: str
    repair_type: str
    submit_time: datetime
    complete_time: Optional[datetime]
    status: OrderStatus
    technician: str

    @property
    def processing_hours(self) -> Optional[float]:
        if self.complete_time and self.submit_time:
            delta = self.complete_time - self.submit_time
            return delta.total_seconds() / 3600
        return None

    @property
    def is_overdue(self) -> bool:
        if self.status != OrderStatus.COMPLETED:
            now = datetime.now()
            delta = now - self.submit_time
            return delta.total_seconds() / 3600 > 72
        return False

    @property
    def overdue_hours(self) -> Optional[float]:
        if self.is_overdue:
            now = datetime.now()
            return (now - self.submit_time).total_seconds() / 3600
        return None
