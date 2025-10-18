import json
import asyncio
import logging
from logging import getLogger

from bleak import BleakClient

logger = getLogger(__name__)

DEFAULT_HB_NOTIFY_INTERVAL = 60

DEFAULT_BATTERY_LEVEL_CHARACTERISTIC = "00002A19-0000-1000-8000-00805F9B34FB"
DEFAULT_CAMG_AIR_CO2_CHARACTERISTIC = "D44BC439-ABFD-45A2-B575-925416129601"


def config_logger():
    """ Configure logger format and level. """
    log_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(logging.Formatter(log_format))
    logger.addHandler(console_handler)
    logger.setLevel(logging.DEBUG)


def load_config(config_file: str) -> dict | None:
    """ Load configuration from a JSON file. """
    # Read config from json file.
    logger.info(f"loading config: file={config_file}")

    try:
        fo = open(config_file, "r")
        config = json.load(fo)
    except Exception as e:
        logger.error(f"failed to load config: error={e}")
        return None
    
    # Validate homebridge field: Check if webhook_url is defined.
    if "homebridge" not in config or "webhook_url" not in config["homebridge"]:
        logger.error("no homebridge webhook_url config found")
        return None

    # Validate devices field: Check if devices field empty.
    if "devices" not in config or not config["devices"]:
        logger.error("no devices config found")
        return None
    
    return config


async def get_battery_level(client, disconnect_event: asyncio.Event, 
                            battery_data_characteristic: str = DEFAULT_BATTERY_LEVEL_CHARACTERISTIC,
                            notify_interval: int = DEFAULT_HB_NOTIFY_INTERVAL) -> int:
    """ Get battery level periodically. """
    while disconnect_event.is_set() is False:
        try:
            value = await client.read_gatt_char(battery_data_characteristic)
            value = int.from_bytes(value, byteorder="little")
            logger.debug(f"battery level: value={value}%")
        except Exception as e:
            logger.warning(f"failed to read battery level: error={e}")
            await asyncio.sleep(10)
        else:
            await asyncio.sleep(notify_interval)


def handle_sensor_notify(_, data: bytearray):
    """ Handle sensor data from sensor """
    if len(data) != 20:
        logger.warning(f"sensor data is not valid: size={len(data)} (expected: 20)")
        return

    values = {}
    values['temp'] = data[1]  # Read only second byte (first byte seems just increment value)
    values['humi'] = data[3]  # Read only second byte (first byte seems just increment value)
    values['co2'] = int.from_bytes(data[4:6], byteorder="big", signed=False)
    values['voc'] = int.from_bytes(data[6:8], byteorder="big", signed=False)
    values['pm10'] = int.from_bytes(data[10:12], byteorder="big", signed=False)
    values['pm25'] = int.from_bytes(data[8:10], byteorder="big", signed=False)

    logger.debug(f"sensor data received: values={values}")


async def read_sensor_data(device: dict, interruption_event: asyncio.Event):
    """ Main read loop for sensor """
    if not device.get("mac_address"):
        logger.error("device mac address is not defined")
        return

    while not interruption_event.is_set():
        # Connect to the sensor
        try:
            ble_client = BleakClient(device['mac_address'], disconnected_callback=lambda _: interruption_event.set())
            await ble_client.connect()
        except Exception as e:
            logger.warning(f"failed to connect to sensor: device_id={device['device_id']}, error={e}")
            await asyncio.sleep(3)
            continue
        else:
            logger.info(f"sensor connected: device_id={device['device_id']}, mac_address={device['mac_address']}")

            # Start notifications and battery level monitoring
            await ble_client.start_notify(device.get('bt_sensor_characteristic'), handle_sensor_notify)
            asyncio.create_task(get_battery_level(ble_client, interruption_event, device.get('bt_battery_level_characteristic')))

            # Wait until disconnected
            await interruption_event.wait()
        finally:
            if ble_client.is_connected:
                logger.info(f"sensor disconnected: device_id={device['device_id']}, mac_address={device['mac_address']}")
                await ble_client.disconnect()


async def main(interruption_event: asyncio.Event):
    """ Main entry point """
    config_logger()

    config = load_config("config.json")

    if not config:
        logger.error("invalid configuration, exiting")
        return

    tasks = []
    for device in config['devices']:
        tasks.append(asyncio.create_task(read_sensor_data(device, interruption_event)))

    try:
        await interruption_event.wait()
    except asyncio.CancelledError:
        logger.info("interruption received, stopping...")
        interruption_event.set()

    while True:
        all_done = all(task.done() for task in tasks)
        if all_done:
            break
        await asyncio.sleep(1)

    logger.info("all tasks completed, program exiting")


if __name__ == "__main__":
    interruption_event = asyncio.Event()

    try:
        asyncio.run(main(interruption_event))
    except KeyboardInterrupt:
        logger.info("keyboard interruption received, exiting...")
        interruption_event.set()
