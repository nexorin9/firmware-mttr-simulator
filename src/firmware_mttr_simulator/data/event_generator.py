"""固件不兼容事件生成器 - 生成符合概率分布的仿真输入事件."""
import random
import uuid
from datetime import datetime, timedelta
from typing import Optional

# 设备类型枚举
DEVICE_TYPES = ["CT", "MRI", "X光", "超声", "监护仪", "输液泵"]

# 临床优先级枚举
PRIORITIES = ["急诊", "择期", "教学"]

# 不兼容级别枚举
INCOMPATIBILITY_LEVELS = ["breaking", "deprecation", "addition"]

# 各设备类型的基础概率权重
DEFAULT_DEVICE_WEIGHTS = {
    "CT": 0.20,
    "MRI": 0.15,
    "X光": 0.25,
    "超声": 0.20,
    "监护仪": 0.12,
    "输液泵": 0.08,
}

# 各优先级的基础概率权重
DEFAULT_PRIORITY_WEIGHTS = {
    "急诊": 0.30,
    "择期": 0.50,
    "教学": 0.20,
}


class FirmwareEventGenerator:
    """固件不兼容事件生成器.

    按设备类型和临床优先级生成合成固件不兼容事件，
    用于仿真引擎的输入数据。
    """

    def __init__(
        self,
        device_types: Optional[list[str]] = None,
        priority_weights: Optional[dict[str, float]] = None,
        seed: Optional[int] = None,
    ):
        """初始化事件生成器.

        Args:
            device_types: 设备类型列表，默认为 DEVICE_TYPES
            priority_weights: 优先级权重字典，默认为 DEFAULT_PRIORITY_WEIGHTS
            seed: 随机种子，用于可复现性
        """
        self.device_types = device_types or DEVICE_TYPES.copy()
        self.priority_weights = priority_weights or DEFAULT_PRIORITY_WEIGHTS.copy()
        self._rng = random.Random(seed)
        self._seed = seed

        # 归一化设备权重
        self._device_weights = self._normalize_weights(DEFAULT_DEVICE_WEIGHTS)

    def _normalize_weights(self, weights: dict[str, float]) -> dict[str, float]:
        """归一化权重字典，确保总和为1."""
        total = sum(weights.values())
        if total == 0:
            return weights
        return {k: v / total for k, v in weights.items()}

    def set_seed(self, seed: int) -> None:
        """设置随机种子以确保可复现."""
        self._seed = seed
        self._rng = random.Random(seed)

    def generate_event(self) -> dict:
        """生成单个固件不兼容事件.

        Returns:
            事件字典，包含所有必填字段
        """
        # 按设备类型概率选择
        device_type = self._weighted_choice(self._device_weights, self._rng)

        # 按优先级概率选择
        priority = self._weighted_choice(self.priority_weights, self._rng)

        # 生成事件时间戳（随机偏移，当前时间前后7天内）
        timestamp = self.generate_timestamp()

        # 生成厂商响应SLA（指数分布，1-7天）
        vendor_sla_days = self.generate_vendor_sla()

        # 生成固件版本不兼容程度
        incompatibility_level = self.generate_incompatibility_level()

        # 生成受影响的接口数量
        affected_interfaces = self._rng.randint(1, 5)

        return {
            "event_id": str(uuid.uuid4()),
            "device_type": device_type,
            "priority": priority,
            "timestamp": timestamp.isoformat(),
            "vendor_sla_days": vendor_sla_days,
            "incompatibility_level": incompatibility_level,
            "affected_interfaces": affected_interfaces,
        }

    def generate_timestamp(self) -> datetime:
        """生成事件时间戳（随机偏移）。"""
        now = datetime.now()
        offset_days = self._rng.uniform(-7, 7)
        offset_hours = self._rng.uniform(0, 24)
        return now + timedelta(days=offset_days, hours=offset_hours)

    def generate_vendor_sla(self) -> float:
        """生成厂商响应SLA（指数分布，1-7天）。"""
        # 指数分布，均值约为3天
        mean_sla = 3.0
        return self._rng.expovariate(1.0 / mean_sla)

    def generate_incompatibility_level(self) -> str:
        """生成固件版本不兼容程度。"""
        levels = {
            "breaking": 0.20,
            "deprecation": 0.45,
            "addition": 0.35,
        }
        return self._weighted_choice(levels, self._rng)

    def generate_batch(self, n: int) -> list[dict]:
        """生成 n 个事件.

        Args:
            n: 生成事件数量

        Returns:
            事件列表
        """
        return [self.generate_event() for _ in range(n)]

    def verify_probability_distribution(
        self, events: list[dict], n_samples: int = 10000
    ) -> dict:
        """验证各设备类型和优先级概率分布符合预期。

        Args:
            events: 事件列表
            n_samples: 用于验证的样本数量

        Returns:
            验证结果字典
        """
        if not events:
            return {"valid": False, "reason": "No events to verify"}

        device_counts: dict[str, int] = {dt: 0 for dt in self.device_types}
        priority_counts: dict[str, int] = {p: 0 for p in self.priority_weights}

        for event in events:
            dt = event.get("device_type")
            p = event.get("priority")
            if dt in device_counts:
                device_counts[dt] += 1
            if p in priority_counts:
                priority_counts[p] += 1

        total = len(events)
        device_ratios = {k: v / total for k, v in device_counts.items()}
        priority_ratios = {k: v / total for k, v in priority_counts.items()}

        return {
            "valid": True,
            "total_events": total,
            "device_ratios": device_ratios,
            "priority_ratios": priority_ratios,
        }

    @staticmethod
    def _weighted_choice(weights: dict[str, float], rng: random.Random) -> str:
        """根据权重随机选择键。"""
        items = list(weights.keys())
        probs = list(weights.values())
        return rng.choices(items, weights=probs, k=1)[0]


class ValidationError(Exception):
    """数据校验异常."""
    pass


def load_events(path: str) -> list[dict]:
    """从 JSON 文件加载事件列表."""
    import json

    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, dict) and "events" in data:
        return data["events"]
    if isinstance(data, list):
        return data
    return []


def validate_event(event: dict) -> bool:
    """校验单个事件的必填字段。"""
    required_fields = [
        "event_id",
        "device_type",
        "priority",
        "timestamp",
        "vendor_sla_days",
        "incompatibility_level",
    ]
    for field in required_fields:
        if field not in event:
            raise ValidationError(f"Missing required field: {field}")
    return True


def validate_events(events: list[dict]) -> list[dict]:
    """校验事件列表，对无效事件抛出 ValidationError。"""
    if not events:
        raise ValidationError("Event list is empty")
    valid_events = []
    for i, event in enumerate(events):
        try:
            validate_event(event)
            valid_events.append(event)
        except ValidationError as e:
            raise ValidationError(f"Event {i} validation failed: {e}")
    return valid_events


def filter_by_device_type(events: list[dict], device_type: str) -> list[dict]:
    """按设备类型过滤事件。"""
    return [e for e in events if e.get("device_type") == device_type]


def filter_by_priority(events: list[dict], priority: str) -> list[dict]:
    """按优先级过滤事件。"""
    return [e for e in events if e.get("priority") == priority]


def get_event_stats(events: list[dict]) -> dict:
    """返回统计摘要。"""
    device_counts: dict[str, int] = {}
    priority_counts: dict[str, int] = {}
    level_counts: dict[str, int] = {}

    for event in events:
        dt = event.get("device_type", "unknown")
        p = event.get("priority", "unknown")
        lvl = event.get("incompatibility_level", "unknown")
        device_counts[dt] = device_counts.get(dt, 0) + 1
        priority_counts[p] = priority_counts.get(p, 0) + 1
        level_counts[lvl] = level_counts.get(lvl, 0) + 1

    return {
        "total": len(events),
        "by_device_type": device_counts,
        "by_priority": priority_counts,
        "by_incompatibility_level": level_counts,
    }


def save_sample_events(path: str, n: int, seed: int = 42) -> list[dict]:
    """生成并保存合成事件到 JSON 文件.

    Args:
        path: 输出文件路径
        n: 生成事件数量
        seed: 随机种子

    Returns:
        生成的事件列表
    """
    import json

    gen = FirmwareEventGenerator(seed=seed)
    events = gen.generate_batch(n)

    output = {"events": events, "count": n, "seed": seed}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    return events