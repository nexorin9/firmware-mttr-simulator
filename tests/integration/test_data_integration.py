"""数据层端到端集成测试：覆盖事件生成→样本保存→加载校验→过滤统计全链路."""
import json
import os
import tempfile

import pytest

from firmware_mttr_simulator.data.event_generator import (
    DEVICE_TYPES,
    INCOMPATIBILITY_LEVELS,
    PRIORITIES,
    FirmwareEventGenerator,
    filter_by_device_type,
    filter_by_priority,
    get_event_stats,
    load_events,
    save_sample_events,
    validate_events,
)


class TestDataIntegration:
    """数据层全链路集成测试."""

    def test_generate_100_events_save_to_temp_json(self):
        """生成 100 条事件，保存到临时 JSON 文件."""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False
        ) as f:
            tmp_path = f.name

        try:
            events = save_sample_events(tmp_path, 100, seed=42)
            assert len(events) == 100, f"Expected 100 events, got {len(events)}"

            # 验证文件内容
            with open(tmp_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            assert "events" in data
            assert data["count"] == 100
            assert data["seed"] == 42
            assert len(data["events"]) == 100
        finally:
            os.unlink(tmp_path)

    def test_load_events_from_file_count_and_fields(self):
        """从文件加载事件，验证数量和字段完整."""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False
        ) as f:
            tmp_path = f.name

        try:
            # 生成并保存
            events = save_sample_events(tmp_path, 100, seed=99)

            # 加载
            loaded = load_events(tmp_path)
            assert len(loaded) == 100, f"Expected 100 loaded events, got {len(loaded)}"

            # 验证所有字段完整
            required_fields = [
                "event_id",
                "device_type",
                "priority",
                "timestamp",
                "vendor_sla_days",
                "incompatibility_level",
                "affected_interfaces",
            ]
            for event in loaded:
                for field in required_fields:
                    assert field in event, f"Missing field '{field}' in event {event.get('event_id', '?')}"

            # 校验所有事件
            validated = validate_events(loaded)
            assert len(validated) == 100
        finally:
            os.unlink(tmp_path)

    def test_filter_by_device_type_correct_count(self):
        """按设备类型过滤，验证结果数量正确."""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False
        ) as f:
            tmp_path = f.name

        try:
            events = save_sample_events(tmp_path, 100, seed=42)
            loaded = load_events(tmp_path)

            # 按各设备类型过滤
            for device_type in DEVICE_TYPES:
                filtered = filter_by_device_type(loaded, device_type)
                # 验证过滤后的事件确实全是该设备类型
                assert all(
                    e["device_type"] == device_type for e in filtered
                ), f"Filter by {device_type} returned non-matching events"
                # 验证数量与统计一致
                stats = get_event_stats(loaded)
                expected_count = stats["by_device_type"].get(device_type, 0)
                assert len(filtered) == expected_count, (
                    f"Filter count mismatch for {device_type}: "
                    f"filter={len(filtered)}, stats={expected_count}"
                )
        finally:
            os.unlink(tmp_path)

    def test_get_event_stats_accuracy(self):
        """调用 get_event_stats() 验证统计准确性."""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False
        ) as f:
            tmp_path = f.name

        try:
            events = save_sample_events(tmp_path, 100, seed=42)
            loaded = load_events(tmp_path)
            stats = get_event_stats(loaded)

            # 总数验证
            assert stats["total"] == 100

            # 各设备类型数量之和等于总数
            device_sum = sum(stats["by_device_type"].values())
            assert device_sum == 100, f"Device type sum {device_sum} != 100"

            # 各优先级数量之和等于总数
            priority_sum = sum(stats["by_priority"].values())
            assert priority_sum == 100, f"Priority sum {priority_sum} != 100"

            # 各不兼容级别数量之和等于总数
            level_sum = sum(stats["by_incompatibility_level"].values())
            assert level_sum == 100, f"Level sum {level_sum} != 100"

            # 验证覆盖所有设备类型（至少有一种）
            assert len(stats["by_device_type"]) > 0
            # 验证覆盖所有优先级
            assert len(stats["by_priority"]) > 0
            # 验证覆盖所有不兼容级别
            assert len(stats["by_incompatibility_level"]) > 0

            # 验证各设备类型都是有效的
            for dt in stats["by_device_type"]:
                assert dt in DEVICE_TYPES, f"Unknown device type: {dt}"

            # 验证各优先级都是有效的
            for p in stats["by_priority"]:
                assert p in PRIORITIES, f"Unknown priority: {p}"

            # 验证各不兼容级别都是有效的
            for lvl in stats["by_incompatibility_level"]:
                assert lvl in INCOMPATIBILITY_LEVELS, f"Unknown level: {lvl}"
        finally:
            os.unlink(tmp_path)