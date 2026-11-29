"""Relays App for HA Arduino Dashboard."""
import logging
from functools import partial

from homeassistant.components import mqtt
from homeassistant.components.mqtt.models import ReceiveMessage
from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.event import async_track_state_change_event

from ..const import (
    DEFAULT_RELAY_IMAGE,
    DEFAULT_RELAY_NAME,
    RELAY_IMAGE_OPTIONS,
)
from .base import DashboardApp

_LOGGER = logging.getLogger(__name__)


class RelaysApp(DashboardApp):
    """Control configured Home Assistant switches and automations through MQTT."""

    def __init__(self, hass, entry: ConfigEntry, options: dict[str, object]):
        super().__init__(
            hass,
            entry_id=entry.entry_id,
            app_id="relays",
            name="Arduino Relays Dashboard",
        )
        self.entry = entry
        self._options = dict(options)
        self.relay_configs = [
            (
                relay,
                options.get(f"relays_relay_{relay}_entity"),
                options.get(f"relays_relay_{relay}_enabled", True) is True,
                self._get_relay_name(options, relay),
            )
            for relay in range(1, 7)
        ]
        self.relays = [
            (relay, entity_id)
            for relay, entity_id, relay_enabled, _name in self.relay_configs
            if relay_enabled
            if isinstance(entity_id, str) and entity_id
        ]

    @staticmethod
    def _get_relay_name(options: dict[str, object], relay: int) -> str:
        """Return the configured relay name or its default."""
        name = options.get(f"relays_relay_{relay}_name")
        return name if isinstance(name, str) and name else DEFAULT_RELAY_NAME

    @staticmethod
    def _get_relay_image(options: dict[str, object], relay: int) -> str:
        """Return the configured relay image or its default."""
        image = options.get(f"relays_relay_{relay}_image")
        if image == "Switch":
            return "Slider"
        return (
            image
            if isinstance(image, str) and image in RELAY_IMAGE_OPTIONS
            else DEFAULT_RELAY_IMAGE
        )

    @staticmethod
    def _get_custom_image_string(options: dict[str, object], relay: int) -> str:
        """Return the custom image string configured for a relay."""
        value = options.get(f"relays_relay_{relay}_custom_image_string")
        return value if isinstance(value, str) else ""

    async def async_setup(self, enabled: bool = True):
        """Publish relay configuration and subscribe when the app is enabled."""
        for relay, entity_id, relay_enabled, name in self.relay_configs:
            await self.publish_data(
                f"relay{relay}/enabled",
                "on"
                if enabled
                and relay_enabled
                and isinstance(entity_id, str)
                and entity_id
                else "off",
            )
            await self.publish_data(f"relay{relay}/name", name)
            await self.publish_data(
                f"relay{relay}/image",
                self._get_relay_image(self._options, relay),
            )
            custom_image_string = self._get_custom_image_string(
                self._options, relay
            )
            if custom_image_string:
                await self.publish_data(
                    f"relay{relay}/image/custom",
                    custom_image_string,
                )

        if not enabled:
            return

        await super().async_setup()
        _LOGGER.info("Setting up Relays App...")

        for relay, entity_id in self.relays:
            unsubscribe = await mqtt.async_subscribe(
                self.hass,
                f"relays/relay{relay}",
                partial(
                    self._async_on_mqtt_message,
                    entity_id=entity_id,
                ),
            )
            self.entry.async_on_unload(unsubscribe)

        if self.relays:
            unsubscribe = async_track_state_change_event(
                self.hass,
                list({entity_id for _, entity_id in self.relays}),
                self._async_on_relay_state_change,
            )
            self.entry.async_on_unload(unsubscribe)

    async def async_apply_option_updates(self, options: dict[str, object]) -> bool:
        """Apply relay name and image changes without reloading the integration."""
        changed_keys = {
            key
            for key in self._options.keys() | options.keys()
            if self._options.get(key) != options.get(key)
        }
        if not changed_keys:
            return True

        supported_keys = {
            f"relays_relay_{relay}_{suffix}"
            for relay in range(1, 7)
            for suffix in ("name", "image", "custom_image_string")
        }
        if not changed_keys.issubset(supported_keys):
            self._options = dict(options)
            return False

        self._options = dict(options)
        self.relay_configs = [
            (
                relay,
                entity_id,
                relay_enabled,
                self._get_relay_name(options, relay),
            )
            for relay, entity_id, relay_enabled, _name in self.relay_configs
        ]

        for relay in range(1, 7):
            if f"relays_relay_{relay}_name" in changed_keys:
                await self.publish_data(
                    f"relay{relay}/name",
                    self._get_relay_name(options, relay),
                )
            if f"relays_relay_{relay}_image" in changed_keys:
                await self.publish_data(
                    f"relay{relay}/image",
                    self._get_relay_image(options, relay),
                )
            if f"relays_relay_{relay}_custom_image_string" in changed_keys:
                custom_image_string = self._get_custom_image_string(options, relay)
                if custom_image_string:
                    await self.publish_data(
                        f"relay{relay}/image/custom",
                        custom_image_string,
                    )

        return True

    async def _async_on_mqtt_message(
        self,
        message: ReceiveMessage,
        entity_id: str,
    ) -> None:
        """Toggle the configured switch or automation for an MQTT command."""
        if message.payload != "Switch":
            return

        entity_domain = entity_id.split(".", maxsplit=1)[0]
        if entity_domain not in {"switch", "automation"}:
            _LOGGER.warning(
                "Ignoring relay command for unsupported entity: %s", entity_id
            )
            return

        await self.hass.services.async_call(
            entity_domain, "toggle", {"entity_id": entity_id}
        )

    async def _async_on_relay_state_change(self, event) -> None:
        """Publish changed relay states to their retained MQTT topics."""
        entity_id = event.data.get("entity_id")
        old_state = event.data.get("old_state")
        new_state = event.data.get("new_state")
        if new_state is None:
            return

        for relay, configured_entity in self.relays:
            if configured_entity != entity_id:
                continue
            if old_state is not None and old_state.state == new_state.state:
                continue

            await self.publish_data(
                f"relay{relay}",
                new_state.state,
                retain=True,
            )
