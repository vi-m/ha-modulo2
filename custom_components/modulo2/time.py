import datetime
import logging
import struct

from bleak import BleakClient
from homeassistant.components.bluetooth import async_ble_device_from_address
from homeassistant.components.time import TimeEntity
from homeassistant.helpers.restore_state import RestoreEntity

_LOGGER = logging.getLogger(__name__)

MAC = "AA:BB:CC:DD:EE:FF"  # replace with your lamp's BLE address

CHAR_CLOCK        = "C9D9BFF2-324C-4B79-BBAF-8A473E6540EC"
CHAR_START        = "C9D9BFF7-324C-4B79-BBAF-8A473E6540EC"
CHAR_START_MIRROR = "C9D9BFF8-324C-4B79-BBAF-8A473E6540EC"
CHAR_END          = "C9D9BFF9-324C-4B79-BBAF-8A473E6540EC"
CHAR_END_MIRROR   = "C9D9BFFA-324C-4B79-BBAF-8A473E6540EC"


def _time_to_bytes(t: datetime.time) -> bytes:
    seconds = t.hour * 3600 + t.minute * 60
    return struct.pack("<I", seconds)


async def async_setup_platform(hass, config, async_add_entities, discovery_info=None):
    async_add_entities([
        Modulo2Time(
            hass,
            name="Modulo2 Début programme",
            unique_id="modulo2_schedule_start",
            chars=[CHAR_START, CHAR_START_MIRROR],
            initial=datetime.time(9, 30),
        ),
        Modulo2Time(
            hass,
            name="Modulo2 Fin programme",
            unique_id="modulo2_schedule_end",
            chars=[CHAR_END, CHAR_END_MIRROR],
            initial=datetime.time(18, 30),
        ),
    ])


class Modulo2Time(TimeEntity, RestoreEntity):
    _attr_icon = "mdi:clock-outline"

    def __init__(self, hass, name, unique_id, chars, initial):
        self._hass = hass
        self._attr_name = name
        self._attr_unique_id = unique_id
        self._chars = chars
        self._attr_native_value = initial

    async def async_added_to_hass(self) -> None:
        last_state = await self.async_get_last_state()
        if last_state and last_state.state not in (None, "unknown", "unavailable"):
            try:
                self._attr_native_value = datetime.time.fromisoformat(last_state.state)
            except ValueError:
                pass

    async def async_set_value(self, value: datetime.time) -> None:
        self._attr_native_value = value
        self.async_write_ha_state()
        device = async_ble_device_from_address(self._hass, MAC, connectable=True)
        if device is None:
            _LOGGER.warning("Modulo2 not found by the BLE scanner — HA state updated, BLE sync deferred to next startup")
            return
        data = _time_to_bytes(value)
        now = datetime.datetime.now().time()
        clock_data = _time_to_bytes(now)
        try:
            async with BleakClient(device) as client:
                await client.write_gatt_char(CHAR_CLOCK, clock_data)
                for char_uuid in self._chars:
                    await client.write_gatt_char(char_uuid, data)
            _LOGGER.info("Modulo2 clock synced to %s, %s → %s", now, self._attr_name, value)
        except Exception as e:
            _LOGGER.error("Modulo2 schedule write failed (HA state already updated): %s", e)
