"""把云端拉取的充电订单明细写入 Home Assistant 长期统计。

统计 id 形如 ``linchr:<device>_energy``，每个有订单的小时贡献一个数据点，
供 ``statistics-graph`` 卡片直接画折线（chart_type: line, stat_types: [change]）。
"""
from __future__ import annotations

import logging
from datetime import timezone
from typing import Any

from homeassistant.core import HomeAssistant

from .util import order_statistic_points, statistic_object_id

_LOGGER = logging.getLogger(__name__)

SOURCE = "linchr"
UNIT = "kWh"

try:  # HA 2025.2+ 要求显式 mean_type
    from homeassistant.components.recorder.statistics import StatisticMeanType
except ImportError:  # pragma: no cover - 旧版本没有该枚举
    StatisticMeanType = None  # type: ignore[assignment]


def statistic_id(device_id: str) -> str:
    return f"{SOURCE}:{statistic_object_id(device_id)}"


def _metadata(device_id: str, name: str) -> Any:
    from homeassistant.components.recorder.statistics import StatisticMetaData

    kwargs: dict[str, Any] = {
        "has_sum": True,
        "name": f"领充 {name} 充电明细",
        "source": SOURCE,
        "statistic_id": statistic_id(device_id),
        "unit_of_measurement": UNIT,
        "unit_class": "energy",
    }
    if StatisticMeanType is not None:
        kwargs["mean_type"] = StatisticMeanType.NONE
    else:
        kwargs["has_mean"] = False
    return StatisticMetaData(**kwargs)


async def async_import_orders(
    hass: HomeAssistant,
    device_id: str,
    name: str,
    rows: list[dict[str, Any] | None],
) -> bool:
    """提交整点统计。相同统计 ID 和整点会被更新，避免导入失败时丢掉旧数据。"""
    if "recorder" not in hass.config.components:
        _LOGGER.debug("未启用 recorder，跳过充电明细统计导入")
        return False

    points = order_statistic_points(rows)
    if not points:
        return False

    from homeassistant.components.recorder import get_instance
    from homeassistant.components.recorder.statistics import (
        StatisticData,
        async_add_external_statistics,
        statistic_during_period,
    )

    sid = statistic_id(device_id)
    # 年限缩短或跨年时，接续窗口之前的累计值，避免曲线出现负增量。
    previous = await get_instance(hass).async_add_executor_job(
        statistic_during_period, hass, None, points[0]["start"].astimezone(timezone.utc),
        sid, {"change"}, {"energy": UNIT},
    )
    offset = previous.get("change") or 0.0
    payload = [
        StatisticData(
            start=item["start"],
            state=item["state"],
            sum=round(offset + item["sum"], 3),
        )
        for item in points
    ]
    try:
        async_add_external_statistics(hass, _metadata(device_id, name), payload)
    except Exception as err:  # noqa: BLE001
        _LOGGER.warning("写入充电明细统计 %s 失败：%s", sid, err)
        return False
    _LOGGER.info("充电统计已提交至 recorder：%s，共 %s 个数据点", sid, len(payload))
    return True
