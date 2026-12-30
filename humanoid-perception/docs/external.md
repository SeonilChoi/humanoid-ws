# 외부 프로그램 (ARTI-H1)

이 저장소에 넣지 않고 따로 받아 빌드하는 프로그램이다. 모두 별도 프로세스로 돌고, 이 저장소와는 ROS 2 토픽으로만 주고받는다. 판은 아래 커밋으로 고정한다.

> LiDAR 드라이버와 깊이 카메라 드라이버는 2026-12-22에 Jetson(ROS 2 Humble)에서 받아 빌드하고 실행했다. 나머지는 아직 받거나 빌드해 보지 않았고, 2026-12-21에 각 저장소의 파일을 읽어 적은 것이다. 받기 전에 이름, 출처, 크기를 확인하고 받는다.

## 목록

| 프로그램 | 쓰임 | 저장소 (브랜치) | 고정한 커밋 | 라이선스 |
|---|---|---|---|---|
| `unilidar_sdk2` | LiDAR 드라이버 | `unitreerobotics/unilidar_sdk2` (`main`) | `0e3c51f` | BSD-3 |
| `FAST_LIO` | 지도 만들기 | `hku-mars/FAST_LIO` (`ROS2`) | `cc3c9e8` | GPL-2.0 |
| `ikd-Tree` | 위의 서브모듈 | `hku-mars/ikd-Tree` (`fast_lio`) | `e2e3f4e` | GPL-2.0 |
| `livox_ros_driver2` | 위의 빌드에 필요 | `Livox-SDK/livox_ros_driver2` | 받을 때 정한다 | 받을 때 확인 |
| `lidar_localization_ros2` | 지도 위 위치 찾기 | `rsasaki0109/lidar_localization_ros2` (`v1.15.0`) | `b44364e` | BSD-2 |
| `ndt_omp_ros2` | 위의 빌드에 필요 | `rsasaki0109/ndt_omp_ros2` (`humble`) | 받을 때 정한다 | 받을 때 확인 |
| `OrbbecSDK_ROS2` | 깊이 카메라 드라이버 | `orbbec/OrbbecSDK_ROS2` (`v2.10.7`) | `eceb296` | Apache-2.0 |

전체 커밋 값:

```
unilidar_sdk2            0e3c51f512e6b8ff60b8c32f160b412cb48445c2
FAST_LIO (ROS2)          cc3c9e8b1469b33b8072764d6db2348ed6dc597f
ikd-Tree (fast_lio)      e2e3f4e9d3b95a9e66b1ba83dc98d4a05ed8a3c4
lidar_localization_ros2  b44364ed503453b5d8aa24c2ffa89e83863f2d96
OrbbecSDK_ROS2           eceb296877ef22230e3da7da73dfa5f311875a79
```

## GPL 코드

- 지도 만들기 프로그램은 GPL-2.0이다. 이 저장소에 소스를 복사하지 않고, 링크하지 않고, 고친 것을 넣지 않는다.
- 지도 만들기는 운영 전에 한 번 하는 일이고, 로봇이 움직이는 동안에는 돌지 않는다.
- 이 저장소가 갖는 것은 그 프로그램에 넘기는 설정 파일(`config/arti_h1/mapping.yaml`)뿐이다.

## 받는 방법

ROS 2 작업 공간의 `src` 아래에 받는다. 컨트롤러의 작업 공간과 따로 둔다(Jetson에서는 `~/sensor_ws`).

```
cd ~/ros2_ws/src
git clone https://github.com/unitreerobotics/unilidar_sdk2.git
git -C unilidar_sdk2 checkout 0e3c51f512e6b8ff60b8c32f160b412cb48445c2
git clone --recursive -b ROS2 https://github.com/hku-mars/FAST_LIO.git
git -C FAST_LIO checkout cc3c9e8b1469b33b8072764d6db2348ed6dc597f
git -C FAST_LIO submodule update --init --recursive
git clone https://github.com/Livox-SDK/livox_ros_driver2.git
git clone -b humble https://github.com/rsasaki0109/ndt_omp_ros2.git
git clone https://github.com/rsasaki0109/lidar_localization_ros2.git
git -C lidar_localization_ros2 checkout b44364ed503453b5d8aa24c2ffa89e83863f2d96
git clone -b v2-main https://github.com/orbbec/OrbbecSDK_ROS2.git
git -C OrbbecSDK_ROS2 checkout eceb296877ef22230e3da7da73dfa5f311875a79
```

## 빌드할 때 알 것

| 프로그램 | 알 것 |
|---|---|
| LiDAR 드라이버 | 패키지는 `unitree_lidar_ros2/src/unitree_lidar_ros2`. SDK 라이브러리를 상대 경로로 찾으므로 저장소 안에 그대로 둔다 |
| LiDAR 드라이버 | 공식 지원은 오래된 ROS 2 판이지만 Humble에서 빌드된다. 저장소에 ROS 1 패키지가 같이 있어 `--packages-select unitree_lidar_ros2`로 골라 빌드한다 |
| 깊이 카메라 | `--packages-up-to orbbec_camera`로 빌드한다. 받은 크기는 약 213 MB다 |
| 전체 | Jetson(메모리 8 GB)에서는 `MAKEFLAGS="-j2" colcon build --executor sequential`로 빌드한다 |
| LiDAR 드라이버 | 제공하는 실행 파일은 화면 프로그램도 같이 띄운다. 이 저장소의 실행 파일은 노드만 띄운다 |
| 지도 만들기 | 다른 회사 LiDAR의 드라이버 패키지(`livox_ros_driver2`)가 없으면 빌드되지 않는다. 그 드라이버는 자체 SDK와 빌드 스크립트가 필요하다 |
| 지도 만들기 | `--recursive`로 받아야 한다(서브모듈). Python 개발 헤더가 필요하다 |
| 위치 찾기 | `ndt_omp_ros2`가 필요하다. 수명 주기 노드라서 실행 파일이 켜 준다 |
| 깊이 카메라 | udev 규칙 설치가 필요하다(관리자 권한). 설치 명령은 그 저장소 README에 있다 |

## 알려진 문제 (LiDAR)

| 문제 | 확인 방법 |
|---|---|
| 내장 IMU 간격이 고르지 않다는 보고 | `docs/arti_h1_pretests.md` 2번 |
| 시각이 절반 속도로 흐른다는 보고 | 같은 시험의 시계 속도 |
| IMU 방향값의 순서가 표준과 다르다는 보고 | 가만히 두고 방향값을 눈으로 본다 |
| 점의 `ring`이 항상 1 | `mapping.yaml`의 `scan_line`을 2 이상으로 둔다 |
