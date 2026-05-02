from datetime import datetime
from typing import List

from models import RepairOrder, OrderStatus


class DataLoader:
    DATETIME_FORMATS = [
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%Y/%m/%d %H:%M:%S",
        "%Y/%m/%d %H:%M",
        "%Y-%m-%d",
        "%Y/%m/%d",
    ]

    STATUS_MAP = {
        "已完成": OrderStatus.COMPLETED,
        "完成": OrderStatus.COMPLETED,
        "未完成": OrderStatus.PENDING,
        "处理中": OrderStatus.IN_PROGRESS,
        "进行中": OrderStatus.IN_PROGRESS,
    }

    @staticmethod
    def parse_datetime(dt_str: str) -> datetime:
        if not dt_str or dt_str.strip() == '':
            return None

        for fmt in DataLoader.DATETIME_FORMATS:
            try:
                return datetime.strptime(dt_str.strip(), fmt)
            except ValueError:
                continue

        raise ValueError(f"无法解析日期时间格式: {dt_str}")

    @staticmethod
    def parse_status(status_str: str) -> OrderStatus:
        return DataLoader.STATUS_MAP.get(status_str.strip(), OrderStatus.PENDING)

    @classmethod
    def load_from_csv(cls, file_path: str) -> List[RepairOrder]:
        orders = []

        with open(file_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()

        if not lines:
            return orders

        headers = [h.strip() for h in lines[0].split(',')]
        header_indices = {h: i for i, h in enumerate(headers)}

        for line in lines[1:]:
            if not line.strip():
                continue

            parts = [p.strip() for p in line.split(',')]

            try:
                order = RepairOrder(
                    order_id=parts[header_indices.get('工单号', 0)],
                    reporter=parts[header_indices.get('报修人', 1)],
                    repair_type=parts[header_indices.get('维修类型', 2)],
                    submit_time=cls.parse_datetime(parts[header_indices.get('提交时间', 3)]),
                    complete_time=cls.parse_datetime(parts[header_indices.get('完成时间', 4)]) if len(parts) > 4 else None,
                    status=cls.parse_status(parts[header_indices.get('状态', 5)]),
                    technician=parts[header_indices.get('维修人员', 6)],
                )
                orders.append(order)
            except Exception as e:
                print(f"警告: 跳过无效数据行: {line.strip()}, 错误: {e}")

        return orders
