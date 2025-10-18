import os
import asyncio
from bleak import BleakClient

# 환경변수에서 BLE 주소와 UUID를 불러옴
BLE_ADDRESS = os.getenv("BLE_ADDRESS", "00:60:37:5D:53:29") # CamG Air 기본 주소
SENSOR_DATA_CHARACTERISTIC = os.getenv("SENSOR_DATA_CHAR", "D44BC439-ABFD-45A2-B575-925416129601")  # 센서 데이터 특성 UUID
BATTERY_DATA_CHARACTERISTIC = "00002A19-0000-1000-8000-00805F9B34FB"  # 표준 배터리 특성 UUID


# 배터리 레벨을 주기적으로 읽는 비동기 함수
async def get_battery_level(client, disconnect_event):
    while disconnect_event.is_set() is False:
        try:
            value = await client.read_gatt_char(BATTERY_DATA_CHARACTERISTIC)
            value = int.from_bytes(value, byteorder="little")
            print("배터리 레벨:", value, "%")
        except Exception as e:
            print(f"배터리 레벨 읽기 실패: {e}")
            await asyncio.sleep(10)
        else:
            await asyncio.sleep(60)


# 센서 데이터 알림 처리기
def handle_sensor_notify(_, data: bytearray):
    if len(data) != 20:
        print(f"잘못된 데이터 길이: {len(data)} (예상: 20)")
        return

    values = {}
    values['temp'] = data[1]  # 두번째 바이트
    values['humi'] = data[3]  # 두번째 바이트
    values['co2'] = int.from_bytes(data[4:6], byteorder="big", signed=False)
    values['voc'] = int.from_bytes(data[6:8], byteorder="big", signed=False)
    values['pm10'] = int.from_bytes(data[10:12], byteorder="big", signed=False)
    values['pm25'] = int.from_bytes(data[8:10], byteorder="big", signed=False)

    print("센서 데이터:", values)


# BLE 장치와의 연결을 관리하고 알림을 처리하는 비동기 루프
async def read_loop():
    if not BLE_ADDRESS:
        print("BLE_ADDRESS 환경변수가 설정되지 않음")
        return

    while True:
        disconnect_event = asyncio.Event()

        try:
            ble_client = BleakClient(BLE_ADDRESS, disconnected_callback=lambda c: disconnect_event.set())
            await ble_client.connect()
        except Exception as e:
            print(f"Cam.G 센서 연결 실패: {e}")
            await asyncio.sleep(1)
            continue
        else:
            print(f"Cam.G 센서 연결 성공: {BLE_ADDRESS}")

            await ble_client.start_notify(SENSOR_DATA_CHARACTERISTIC, handle_sensor_notify)
            asyncio.create_task(get_battery_level(ble_client, disconnect_event))

            await disconnect_event.wait()
        finally:
            if ble_client.is_connected:
                print(f"Cam.G 센서 연결 해제: {BLE_ADDRESS}")
                await ble_client.disconnect()


if __name__ == "__main__":
    asyncio.run(read_loop())
