# camg-sensor-reader

camg-sensor-reader는 캠핑용 공기질 센서 단말(Cam.G)을 블루투스(BLE)로 연결하여 센서 데이터(온도, 습도, CO2, VOC, PM2.5, PM10)와 배터리 레벨을 읽어 출력하는 간단한 파이썬 프로젝트입니다.

## 개요

이 프로젝트는 Cam.G 계열의 BLE 센서에서 주기적으로 전송되는 GATT 특성(notification)을 구독하여 센서 값을 파싱하고 콘솔로 출력합니다. `bleak` 라이브러리를 사용하며 비동기(asyncio) 기반으로 동작합니다. 실패 시 자동 재연결을 시도합니다.

지원되는 주요 기능
- 센서 데이터(notification) 구독 및 파싱
- 배터리 레벨 주기적 읽기
- 연결 끊김 감지 및 자동 재연결

## 요구 사항

- 블루투스를 지원하는 컴퓨터
- Python 3.12 이상
- 의존 패키지: bleak

## 지원 단말

- CAM.G Air (CAMG-A1000)

## 설치

1. 저장소를 클론하거나 파일을 작업 디렉터리에 복사합니다.
2. 가상환경을 만드는 것을 권장합니다.

Windows PowerShell 예시:

```powershell
python -m venv .venv; .\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e .
```

또는 의존성만 설치하려면:

```powershell
python -m pip install bleak
```

## 사용 방법

환경변수를 사용하여 BLE 장치 주소와 센서 데이터 특성 UUID를 설정할 수 있습니다. 기본 값은 코드에 하드코딩되어 있지만 운영 환경에서는 환경변수로 설정하는 것을 권장합니다.

- BLE_ADDRESS: 장치의 MAC 주소 (예: 00:60:37:5D:53:29)
- SENSOR_DATA_CHAR: 센서 데이터 특성 UUID (기본값: D44BC439-ABFD-45A2-B575-925416129601)

PowerShell 예시:

```powershell
$env:BLE_ADDRESS = "00:60:37:5D:53:29"
$env:SENSOR_DATA_CHAR = "D44BC439-ABFD-45A2-B575-925416129601"
python camg_sensor_reader.py
```

실행하면 센서 데이터와 배터리 레벨이 콘솔에 출력됩니다. 코드의 핵심 동작은 다음과 같습니다.

- `camg_sensor_reader.py`의 `read_loop()`가 BLE 장치에 연결하고 notification을 시작합니다.
- `handle_sensor_notify()`가 수신된 20바이트 데이터를 파싱하여 온도(`temp`), 습도(`humi`), CO2, VOC, PM2.5, PM10 값을 출력합니다.
- `get_battery_level()`가 60초 간격으로 배터리 레벨을 읽어 출력합니다.

## 데이터 포맷

현재 구현은 수신된 notification의 바이트 포맷을 고정된 오프셋으로 파싱합니다 (20바이트 고정). 이 포맷은 센서 펌웨어 버전 및 모델에 따라 다를 수 있으므로, 다른 모델에서는 파싱 로직을 수정해야 할 수 있습니다.

예시 출력:

```
Cam.G 센서 연결 성공: 00:60:37:5D:53:29
센서 데이터: {'temp': 24, 'humi': 50, 'co2': 400, 'voc': 25, 'pm10': 12, 'pm25': 8}
배터리 레벨: 95 %
```

## 문제 해결

- 연결 실패: BLE 주소가 올바른지, 컴퓨터의 블루투스가 활성화되어 있는지 확인하세요.
- 데이터가 출력되지 않음: 올바른 특성 UUID를 사용 중인지 확인하거나, 장치가 notification을 보내는지 확인하세요.

## 라이선스

MIT License
