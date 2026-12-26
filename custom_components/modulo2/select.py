import logging
from bleak import BleakClient
from homeassistant.components.bluetooth import async_ble_device_from_address
from homeassistant.components.select import SelectEntity
from homeassistant.helpers.restore_state import RestoreEntity

_LOGGER = logging.getLogger(__name__)

MAC = "AA:BB:CC:DD:EE:FF"  # replace with your lamp's BLE address
CHAR_MODE = "C9D9BFF5-324C-4B79-BBAF-8A473E6540EC"

MODES = {
    "Faible":    bytes([0x00]),
    "Printemps": bytes([0x32]),
    "Été":       bytes([0x64]),
}


async def async_setup_platform(hass, config, async_add_entities, discovery_info=None):
    async_add_entities([Modulo2Select(hass)])


class Modulo2Select(SelectEntity, RestoreEntity):
    _attr_name = "Modulo2 Mode"
    _attr_unique_id = "modulo2_mode"
    _attr_options = list(MODES.keys())
    _attr_current_option = "Faible"
    _attr_icon = "mdi:sprout"

    def __init__(self, hass):
        self._hass = hass

    async def async_added_to_hass(self) -> None:
        last_state = await self.async_get_last_state()
        if last_state and last_state.state in MODES:
            self._attr_current_option = last_state.state

    async def async_select_option(self, option: str) -> None:
        device = async_ble_device_from_address(self._hass, MAC, connectable=True)
        if device is None:
            _LOGGER.error(
                "Modulo2 not found by the BLE scanner — is it powered on and disconnected from the app?"
            )
            return
        try:
            async with BleakClient(device) as client:
                await client.write_gatt_char(CHAR_MODE, MODES[option])
                self._attr_current_option = option
                self.async_write_ha_state()
                _LOGGER.info("Modulo2 mode set to %s", option)
        except Exception as e:
            _LOGGER.error("Modulo2 write failed: %s", e)
