"""固件不兼容事件生成器单元测试."""
import json
import os
import tempfile

import pytest

from firmware_mttr_simulator.data.event_generator import (
    DEFAULT_DEVICE_WEIGHTS,
    DEFAULT_PRIORITY_WEIGHTS,
    DEVICE_TYPES,
    INCOMPATIBILITY_LEVELS,
    PRIORITIES,
    FirmwareEventGenerator,
    ValidationError,
    filter_by_device_type,
    filter_by_priority,
    get_event_stats,
    load_events,
    save_sample_events,
    validate_event,
    validate_events,
)


class TestFirmwareEventGenerator:
    """FirmwareEventGenerator 测试类."""

    def test_init_default(self):
        """测试默认初始化。"""
        gen = FirmwareEventGenerator()
        assert gen.device_types == DEVICE_TYPES
        assert gen.priority_weights == DEFAULT_PRIORITY_WEIGHTS
        assert gen._seed is None

    def test_init_custom(self):
        """测试自定义参数初始化。"""
        custom_devices = ["CT", "MRI"]
        custom_priorities = {"急诊": 0.6, "择期": 0.4}
        gen = FirmwareEventGenerator(
            device_types=custom_devices,
            priority_weights=custom_priorities,
            seed=12345,
        )
        assert gen.device_types == custom_devices
        assert gen.priority_weights == custom_priorities
        assert gen._seed == 12345

    def test_set_seed(self):
        """测试设置随机种子后生成的事件可复现（仅比较seed影响的字段）。"""
        gen = FirmwareEventGenerator(seed=42)
        event1 = gen.generate_event()
        gen.set_seed(42)
        event2 = gen.generate_event()
        # seed控制：device_type, priority, vendor_sla_days, incompatibility_level, affected_interfaces
        # timestamp 和 event_id 不受seed控制
        seed_dependent_fields = [
            "device_type",
            "priority",
            "vendor_sla_days",
            "incompatibility_level",
            "affected_interfaces",
        ]
        for field in seed_dependent_fields:
            assert event1[field] == event2[field], f"Field {field} differs: {event1[field]} != {event2[field]}"

    def test_generate_event_has_required_fields(self):
        """测试生成事件包含所有必填字段。"""
        gen = FirmwareEventGenerator(seed=42)
        event = gen.generate_event()
        required_fields = [
            "event_id",
            "device_type",
            "priority",
            "timestamp",
            "vendor_sla_days",
            "incompatibility_level",
            "affected_interfaces",
        ]
        for field in required_fields:
            assert field in event, f"Missing field: {field}"

    def test_generate_event_device_type_valid(self):
        """测试生成的设备类型在允许范围内。"""
        gen = FirmwareEventGenerator(seed=42)
        for _ in range(100):
            event = gen.generate_event()
            assert event["device_type"] in DEVICE_TYPES

    def test_generate_event_priority_valid(self):
        """测试生成的优先级在允许范围内。"""
        gen = FirmwareEventGenerator(seed=42)
        for _ in range(100):
            event = gen.generate_event()
            assert event["priority"] in PRIORITIES

    def test_generate_event_incompatibility_level_valid(self):
        """测试生成的不兼容级别在允许范围内。"""
        gen = FirmwareEventGenerator(seed=42)
        for _ in range(100):
            event = gen.generate_event()
            assert event["incompatibility_level"] in INCOMPATIBILITY_LEVELS

    def test_generate_batch_count(self):
        """测试批量生成事件数量。"""
        gen = FirmwareEventGenerator(seed=42)
        events = gen.generate_batch(50)
        assert len(events) == 50

    def test_generate_batch_fields(self):
        """测试批量生成事件的字段完整性。"""
        gen = FirmwareEventGenerator(seed=42)
        events = gen.generate_batch(20)
        for event in events:
            validate_event(event)

    def test_generate_timestamp(self):
        """测试时间戳生成。"""
        gen = FirmwareEventGenerator(seed=42)
        ts = gen.generate_timestamp()
        from datetime import datetime

        assert isinstance(ts, datetime)

    def test_generate_vendor_sla_positive(self):
        """测试厂商SLA为正数。"""
        gen = FirmwareEventGenerator(seed=42)
        for _ in range(100):
            sla = gen.generate_vendor_sla()
            assert sla > 0

    def test_generate_incompatibility_level_valid(self):
        """测试不兼容级别生成。"""
        gen = FirmwareEventGenerator(seed=42)
        for _ in range(100):
            level = gen.generate_incompatibility_level()
            assert level in INCOMPATIBILITY_LEVELS

    def test_verify_probability_distribution(self):
        """测试概率分布验证。"""
        gen = FirmwareEventGenerator(seed=42)
        events = gen.generate_batch(1000)
        result = gen.verify_probability_distribution(events)
        assert result["valid"] is True
        assert result["total_events"] == 1000
        assert "device_ratios" in result
        assert "priority_ratios" in result

    def test_verify_probability_distribution_empty(self):
        """测试空事件列表验证。"""
        gen = FirmwareEventGenerator(seed=42)
        result = gen.verify_probability_distribution([])
        assert result["valid"] is False


class TestValidation:
    """事件校验测试类."""

    def test_validate_event_valid(self):
        """测试有效事件校验通过。"""
        event = {
            "event_id": "test-123",
            "device_type": "CT",
            "priority": "急诊",
            "timestamp": "2026-01-01T00:00:00",
            "vendor_sla_days": 3.0,
            "incompatibility_level": "breaking",
            "affected_interfaces": 2,
        }
        assert validate_event(event) is True

    def test_validate_event_missing_field(self):
        """测试缺少字段时抛出异常。"""
        event = {
            "event_id": "test-123",
            "device_type": "CT",
            # missing other fields
        }
        with pytest.raises(ValidationError):
            validate_event(event)

    def test_validate_events_all_valid(self):
        """测试事件列表校验全部通过。"""
        events = [
            {
                "event_id": f"test-{i}",
                "device_type": "CT",
                "priority": "急诊",
                "timestamp": "2026-01-01T00:00:00",
                "vendor_sla_days": 3.0,
                "incompatibility_level": "breaking",
                "affected_interfaces": 2,
            }
            for i in range(10)
        ]
        validated = validate_events(events)
        assert len(validated) == 10

    def test_validate_events_one_invalid(self):
        """测试事件列表中有一个无效时抛出异常。"""
        events = [
            {
                "event_id": "test-1",
                "device_type": "CT",
                "priority": "急诊",
                "timestamp": "2026-01-01T00:00:00",
                "vendor_sla_days": 3.0,
                "incompatibility_level": "breaking",
                "affected_interfaces": 2,
            },
            {
                "event_id": "test-2",
                "device_type": "CT",
                # missing other fields
            },
        ]
        with pytest.raises(ValidationError):
            validate_events(events)

    def test_validate_events_empty_list(self):
        """测试空列表抛出异常。"""
        with pytest.raises(ValidationError):
            validate_events([])


class TestFilters:
    """事件过滤测试类."""

    def test_filter_by_device_type(self):
        """测试按设备类型过滤。"""
        events = [
            {"device_type": "CT", "priority": "急诊"},
            {"device_type": "MRI", "priority": "择期"},
            {"device_type": "CT", "priority": "教学"},
        ]
        ct_events = filter_by_device_type(events, "CT")
        assert len(ct_events) == 2
        assert all(e["device_type"] == "CT" for e in ct_events)

    def test_filter_by_priority(self):
        """测试按优先级过滤。"""
        events = [
            {"device_type": "CT", "priority": "急诊"},
            {"device_type": "MRI", "priority": "择期"},
            {"device_type": "X光", "priority": "急诊"},
        ]
        urgent_events = filter_by_priority(events, "急诊")
        assert len(urgent_events) == 2
        assert all(e["priority"] == "急诊" for e in urgent_events)


class TestStats:
    """统计摘要测试类."""

    def test_get_event_stats(self):
        """测试统计摘要生成。"""
        events = [
            {"device_type": "CT", "priority": "急诊", "incompatibility_level": "breaking"},
            {"device_type": "MRI", "priority": "择期", "incompatibility_level": "deprecation"},
            {"device_type": "CT", "priority": "择期", "incompatibility_level": "addition"},
        ]
        stats = get_event_stats(events)
        assert stats["total"] == 3
        assert stats["by_device_type"]["CT"] == 2
        assert stats["by_device_type"]["MRI"] == 1
        assert stats["by_priority"]["急诊"] == 1
        assert stats["by_priority"]["择期"] == 2


class TestSaveLoad:
    """样本数据保存与加载测试类."""

    def test_save_sample_events(self):
        """测试保存合成事件。"""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False
        ) as f:
            tmp_path = f.name

        try:
            events = save_sample_events(tmp_path, 50, seed=42)
            assert len(events) == 50

            # 验证文件可加载
            loaded = load_events(tmp_path)
            assert len(loaded) == 50
            validate_events(loaded)
        finally:
            os.unlink(tmp_path)

    def test_load_events_from_file(self):
        """测试从JSON文件加载事件。"""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False
        ) as f:
            tmp_path = f.name

        test_data = {
            "events": [
                {
                    "event_id": f"test-{i}",
                    "device_type": "CT",
                    "priority": "急诊",
                    "timestamp": "2026-01-01T00:00:00",
                    "vendor_sla_days": 3.0,
                    "incompatibility_level": "breaking",
                    "affected_interfaces": 2,
                }
                for i in range(10)
            ]
        }
        json.dump(test_data, open(tmp_path, "w", encoding="utf-8"))

        try:
            loaded = load_events(tmp_path)
            assert len(loaded) == 10
            validate_events(loaded)
        finally:
            os.unlink(tmp_path)

    def test_load_events_list_format(self):
        """测试直接列表格式加载。"""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False
        ) as f:
            tmp_path = f.name

        test_data = [
            {
                "event_id": f"test-{i}",
                "device_type": "CT",
                "priority": "急诊",
                "timestamp": "2026-01-01T00:00:00",
                "vendor_sla_days": 3.0,
                "incompatibility_level": "breaking",
                "affected_interfaces": 2,
            }
            for i in range(5)
        ]
        json.dump(test_data, open(tmp_path, "w", encoding="utf-8"))

        try:
            loaded = load_events(tmp_path)
            assert len(loaded) == 5
        finally:
            os.unlink(tmp_path)

    def test_load_sample_events_json(self):
        """验证 sample_events.json 可被 load_events() 正确加载（Task 9）。"""
        import os

        sample_path = os.path.join(
            os.path.dirname(__file__),
            "..",
            "..",
            "data",
            "sample_events.json",
        )
        assert os.path.exists(sample_path), f"sample_events.json not found at {sample_path}"

        loaded = load_events(sample_path)
        assert len(loaded) >= 100, f"Expected ≥100 events, got {len(loaded)}"

        # 验证所有设备类型均有覆盖
        device_types_found = set(e["device_type"] for e in loaded)
        assert device_types_found == set(DEVICE_TYPES), (
            f"Missing device types: {set(DEVICE_TYPES) - device_types_found}"
        )

        # 验证所有优先级均有覆盖
        priorities_found = set(e["priority"] for e in loaded)
        assert priorities_found == set(PRIORITIES), (
            f"Missing priorities: {set(PRIORITIES) - priorities_found}"
        )

        # 验证所有不兼容级别均有覆盖
        levels_found = set(e["incompatibility_level"] for e in loaded)
        assert levels_found == set(INCOMPATIBILITY_LEVELS), (
            f"Missing incompatibility levels: {set(INCOMPATIBILITY_LEVELS) - levels_found}"
        )

        # 校验所有事件字段完整
        validate_events(loaded)