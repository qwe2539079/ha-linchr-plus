"""Read-only paged history for an authorized charge switch."""

import voluptuous as vol
from homeassistant.auth.permissions.const import POLICY_READ
from homeassistant.core import SupportsResponse
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import config_validation as cv, entity_registry as er

from .const import DOMAIN
from .orders import project, window


def register_orders(hass):
    async def handle(call):
        args = call.data
        target = args["entity_id"]
        uid = call.context.user_id
        if uid:
            user = await hass.auth.async_get_user(uid)
            if (
                not user
                or not user.is_active
                or not user.permissions.check_entity(target, POLICY_READ)
            ):
                raise ServiceValidationError("无权查询该充电桩")
        reg = er.async_get(hass).async_get(target)
        if (
            not reg
            or reg.platform != DOMAIN
            or reg.domain != "switch"
            or not reg.unique_id.endswith("-charge_switch")
            or reg.disabled_by
        ):
            raise ServiceValidationError("请选择领充充电总开关")
        entry = hass.config_entries.async_get_entry(reg.config_entry_id)
        coord = getattr(entry, "runtime_data", None)
        device = reg.unique_id.removesuffix("-charge_switch")
        if not coord or device not in (coord.data or {}) or not coord.api.user_uuid:
            raise HomeAssistantError("充电桩或会话暂不可用")
        try:
            start, end = window(args["start"], args["end"])
        except (ValueError, TypeError, OverflowError):
            raise ServiceValidationError("请使用带时区的起止时间，最长 31 天") from None
        try:
            data = await coord.api.async_get_order_page(
                device, start, end, page_index=args["page"], page_count=args["size"]
            )
            return project(data, args["page"], args["size"])
        except Exception:
            raise HomeAssistantError("订单查询失败或分页数据异常") from None

    hass.services.async_register(
        DOMAIN,
        "get_orders",
        handle,
        schema=vol.Schema(
            {
                vol.Required("entity_id"): cv.entity_id,
                vol.Required("start"): str,
                vol.Required("end"): str,
                vol.Optional("page", default=1): vol.All(
                    int, vol.Range(min=1, max=100)
                ),
                vol.Optional("size", default=100): vol.All(
                    int, vol.Range(min=1, max=100)
                ),
            }
        ),
        supports_response=SupportsResponse.ONLY,
    )
