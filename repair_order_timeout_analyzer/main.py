import argparse
import sys
from datetime import datetime
from typing import List, Dict, Optional
from dataclasses import dataclass
from enum import Enum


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


class DataLoader:
    @staticmethod
    def parse_datetime(dt_str: str) -> Optional[datetime]:
        if not dt_str or dt_str.strip() == '':
            return None
        
        formats = [
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%d %H:%M",
            "%Y/%m/%d %H:%M:%S",
            "%Y/%m/%d %H:%M",
            "%Y-%m-%d",
            "%Y/%m/%d",
        ]
        
        for fmt in formats:
            try:
                return datetime.strptime(dt_str.strip(), fmt)
            except ValueError:
                continue
        
        raise ValueError(f"无法解析日期时间格式: {dt_str}")
    
    @staticmethod
    def parse_status(status_str: str) -> OrderStatus:
        status_map = {
            "已完成": OrderStatus.COMPLETED,
            "完成": OrderStatus.COMPLETED,
            "未完成": OrderStatus.PENDING,
            "处理中": OrderStatus.IN_PROGRESS,
            "进行中": OrderStatus.IN_PROGRESS,
        }
        
        return status_map.get(status_str.strip(), OrderStatus.PENDING)
    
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


class OrderAnalyzer:
    def __init__(self, orders: List[RepairOrder]):
        self.orders = orders
    
    def get_technician_stats(self) -> Dict[str, Dict]:
        stats = {}
        
        for order in self.orders:
            tech = order.technician
            if tech not in stats:
                stats[tech] = {
                    'total_orders': 0,
                    'completed_orders': 0,
                    'total_processing_hours': 0.0,
                    'orders': []
                }
            
            stats[tech]['total_orders'] += 1
            stats[tech]['orders'].append(order)
            
            if order.status == OrderStatus.COMPLETED and order.processing_hours is not None:
                stats[tech]['completed_orders'] += 1
                stats[tech]['total_processing_hours'] += order.processing_hours
        
        for tech, data in stats.items():
            if data['completed_orders'] > 0:
                data['avg_processing_hours'] = data['total_processing_hours'] / data['completed_orders']
            else:
                data['avg_processing_hours'] = 0.0
        
        return stats
    
    def get_overdue_orders(self) -> List[RepairOrder]:
        return [order for order in self.orders if order.is_overdue]
    
    def export_overdue_orders(self, output_file: str) -> int:
        overdue_orders = self.get_overdue_orders()
        
        if not overdue_orders:
            return 0
        
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write("工单号,报修人,维修类型,提交时间,完成时间,状态,维修人员,已超时(小时)\n")
            
            for order in overdue_orders:
                now = datetime.now()
                overdue_hours = (now - order.submit_time).total_seconds() / 3600
                
                complete_time_str = order.complete_time.strftime("%Y-%m-%d %H:%M:%S") if order.complete_time else ""
                
                f.write(
                    f"{order.order_id},{order.reporter},{order.repair_type},"
                    f"{order.submit_time.strftime('%Y-%m-%d %H:%M:%S')},{complete_time_str},"
                    f"{order.status.value},{order.technician},{overdue_hours:.2f}\n"
                )
        
        return len(overdue_orders)
    
    def print_stats(self):
        stats = self.get_technician_stats()
        
        print("\n" + "=" * 80)
        print("维修人员统计报表")
        print("=" * 80)
        print(f"{'维修人员':<15} {'总工单数':<10} {'已完成':<10} {'平均处理时长(小时)':<20}")
        print("-" * 80)
        
        for tech, data in sorted(stats.items()):
            print(
                f"{tech:<15} "
                f"{data['total_orders']:<10} "
                f"{data['completed_orders']:<10} "
                f"{data['avg_processing_hours']:.2f}"
            )
        
        overdue = self.get_overdue_orders()
        print("\n" + "=" * 80)
        print(f"超时工单统计 (超过72小时未完成): {len(overdue)} 个")
        print("=" * 80)
        
        if overdue:
            print(f"{'工单号':<12} {'报修人':<10} {'维修类型':<10} {'提交时间':<20} {'维修人员':<10}")
            print("-" * 80)
            
            for order in overdue:
                print(
                    f"{order.order_id:<12} "
                    f"{order.reporter:<10} "
                    f"{order.repair_type:<10} "
                    f"{order.submit_time.strftime('%Y-%m-%d %H:%M'):<20} "
                    f"{order.technician:<10}"
                )
        else:
            print("无超时工单")
        
        print("=" * 80)


def main():
    parser = argparse.ArgumentParser(
        description='校园维修工单超时统计工具',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
示例:
  python main.py -i orders.csv
  python main.py -i orders.csv -o timeout_orders.csv
  python main.py -i orders.csv --stats-only
        '''
    )
    
    parser.add_argument('-i', '--input', required=True, help='输入的CSV文件路径')
    parser.add_argument('-o', '--output', default='timeout_orders.csv', help='超时工单输出文件路径 (默认: timeout_orders.csv)')
    parser.add_argument('--stats-only', action='store_true', help='仅显示统计信息，不导出超时工单')
    
    args = parser.parse_args()
    
    try:
        print(f"正在读取数据文件: {args.input}")
        orders = DataLoader.load_from_csv(args.input)
        
        if not orders:
            print("错误: 未找到有效工单数据")
            sys.exit(1)
        
        print(f"成功加载 {len(orders)} 条工单数据")
        
        analyzer = OrderAnalyzer(orders)
        analyzer.print_stats()
        
        if not args.stats_only:
            overdue_count = analyzer.export_overdue_orders(args.output)
            if overdue_count > 0:
                print(f"\n超时工单已导出到: {args.output}")
            else:
                print("\n无超时工单，无需导出")
        
    except FileNotFoundError:
        print(f"错误: 文件未找到: {args.input}")
        sys.exit(1)
    except Exception as e:
        print(f"错误: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
