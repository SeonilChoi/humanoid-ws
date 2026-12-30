# ARTI-H1 센서 예비 시험

Jetson과 센서만으로 하는 시험이다. 번호는 `humanoid-ws`(`arti-h1`) `docs/robot.md` 8.3장의 순서와 같다.

- **예비 시험이다. 결과는 기준값으로만 쓰고 통과로 치지 않는다.** 같은 시험을 새 몸체에서 다시 한다.
- 모터 전원을 켜지 않는다. 여기 있는 프로그램은 로봇을 움직이지 않는다.
- 영상과 녹음은 사람이 없는 제한 구역에서만 기록한다. 시험 뒤 필요한 것만 남기고 지운다.
- 결과는 `records/<날짜>/` 아래에 둔다(저장소에 넣지 않는다).
- A~D는 2026-12-22에 Jetson에서 돌려 보았다(결과는 아래 "기준값"). E부터는 아직 돌려 보지 않았다.

## 준비

1. 외부 프로그램을 받아 빌드한다: `docs/external.md`
2. 이 저장소를 빌드한다: `README.md`의 "설치와 시험"
3. LiDAR와 이어진 Jetson 네트워크 포트의 주소를 `192.168.1.2/24`로 둔다(관리자 권한이 필요하다). LiDAR는 `192.168.1.62`다.
4. 깊이 카메라 본체의 스위치를 USB 쪽에 두고 USB 3 포트에 꽂는다.
5. 컨트롤러 쪽 확인(`humanoid-controller`의 `arti_h1/README.md`, "On-board computer experiments")을 먼저 한다.
6. LiDAR 내장 IMU를 켠다. 드라이버를 한 번 실행하면 설정(`lidar.yaml`의 `work_mode`)이 LiDAR에 저장된다. 그다음 LiDAR 전원을 껐다 켜야 반영된다. 한 번만 하면 된다.
7. Jetson의 CPU 설정을 성능형으로 둔다(컨트롤러 README의 J4).

## 시험

| 번호 | 시험 | 명령 | 기록할 것 |
|---|---|---|---|
| 1 | LiDAR 수신 | A | 점 속도, 끊김 |
| 2 | 내장 IMU 시간 간격 | B | `USABLE` 여부, 시계 속도 |
| 3 | 깊이 카메라 수신 | C | 프레임 속도, 끊김 |
| 4 | 모두 켜고 제어 주기 | D | `loop_jitter` 결과, CPU, 온도 |
| 5 | 지도 만들기 | E | 지도 파일 |
| 6 | 표시점 5곳 비교 | F | 점마다 차이 |
| 7 | 가림, 선 뽑기 | G | 위치 모름까지 시간, 이유 |
| 9 | 기록 용량 | H | 초당 용량, 빠진 프레임 |

8번(앞 장애물 거리), 10번(메인 IMU 정지 기록), 11번(LiDAR·카메라 상대 위치), 12번(녹음)은 이 저장소에 프로그램이 없다. 10번은 컨트롤러의 `imu_rate`로 한다.

### A. LiDAR 수신 (1번)

```
ros2 launch humanoid_perception arti_h1_sensors.launch.py camera:=false
ros2 run humanoid_perception stream_intervals --topic /unilidar/cloud --type cloud --seconds 60 --limits config/arti_h1/limits.yaml --out records/lidar_cloud.json
```

### B. 내장 IMU 시간 간격 (2번)

LiDAR를 가만히 둔 채 잰다. 드라이버가 Jetson 시계로 시각을 찍으면 장치 시계 속도는 알 수 없으므로, `lidar.yaml`의 `use_system_timestamp`를 `false`로 바꿔 한 번 더 잰다.

```
ros2 run humanoid_perception stream_intervals --topic /unilidar/imu --type imu --seconds 120 --limits config/arti_h1/limits.yaml --out records/lidar_imu.json
```

- `USABLE`이면 내장 IMU로 지도를 만든다(`mapping.yaml` 그대로).
- `NOT USABLE`이면 메인 IMU를 쓴다. 그때는 LiDAR와 IMU의 상대 위치, 시간 차이를 따로 구해 `mapping.yaml`에 넣어야 한다.

### C. 깊이 카메라 수신 (3번)

```
ros2 launch humanoid_perception arti_h1_sensors.launch.py lidar:=false
ros2 run humanoid_perception stream_intervals --topic /camera/depth/image_raw --type image --seconds 60 --limits config/arti_h1/limits.yaml
ros2 run humanoid_perception stream_intervals --topic /camera/color/image_raw --type image --seconds 60 --limits config/arti_h1/limits.yaml
```

### D. 모두 켜고 제어 주기 (4번)

센서를 하나씩 더 켜 가며 컨트롤러의 `loop_jitter`를 같은 시간 돌린다. 단계: 센서 없음 → LiDAR → 깊이 카메라 추가 → 위치 찾기 추가 → 말하기 추가.

```
ros2 launch humanoid_perception arti_h1_sensors.launch.py
tegrastats --interval 1000 --logfile records/tegrastats.log
```

- `loop_jitter` 실행 방법은 컨트롤러의 `arti_h1/README.md`에 있다. 모터를 열지 않는 시험이다.
- 카메라를 켰을 때 IMU와 모터 버스의 USB 연결이 끊기지 않는지 `dmesg`로 같이 본다.

### E. 지도 만들기 (5번)

LiDAR를 손이나 카트에 얹어 시험 구역을 천천히 한 바퀴 돈다. 시작한 자리를 표시해 둔다(지도의 원점).

```
mkdir -p maps
ros2 launch humanoid_perception arti_h1_mapping.launch.py
ros2 service call /map_save std_srvs/srv/Trigger
```

### F. 표시점 비교 (6번)

바닥에 표시점 5곳 이상을 정하고 원점에서 잰 좌표를 `docs/markers_template.csv` 양식에 적는다. 지도를 만들 때 시작한 자리에서 켠다.

```
ros2 launch humanoid_perception arti_h1_localization.launch.py
ros2 run humanoid_perception marker_sheet capture records/markers.csv --pose-topic /pcl_pose
ros2 run humanoid_perception marker_sheet check records/markers.csv --limits config/arti_h1/limits.yaml
```

### G. 가림, 선 뽑기 (7번)

위치 찾기를 켠 채로 한다. 가림 10번, 선 뽑기 10번을 하고 매번 위치 모름이 되는지, 걸린 시간과 이유를 적는다.

```
ros2 topic echo /perception/pose_state
```

- 가림: LiDAR를 천으로 덮는다. 기대하는 이유는 `few_points` 또는 `alignment`다.
- 선 뽑기: LiDAR의 네트워크 선을 뽑는다. 기대하는 이유는 `no_cloud`다.
- 다시 잇고 나서 `recovering`을 거쳐 돌아오는지도 본다.
- `pose_judge.yaml`의 값은 첫 값이다. 이 시험과 6번 결과로 다시 정한다.

### H. 기록 용량 (9번)

```
ros2 run humanoid_perception record --config config/arti_h1/record.yaml --set camera --out records/camera_60s
ros2 bag info records/camera_60s
```

60초 기록하고 Ctrl+C로 끝낸다. 폴더 크기를 60으로 나눠 초당 용량을 적는다.

## 기준값 (2026-12-22, Jetson, 센서를 가만히 둠)

예비 시험의 값이다. 새 몸체에서 다시 재고 이 값과 비교한다.

| 시험 | 속도 | 간격 (평균, 가장 긺) | 끊김 | 판정 |
|---|---|---|---|---|
| A. LiDAR 점 구름 | 12.0 Hz | 83.5 ms, 88.3 ms | 0 | `USABLE` |
| B. LiDAR 내장 IMU | 249.9 Hz | 4.0 ms, 8.9 ms | 0 | `USABLE` |
| C. 깊이 영상 | 29.3 Hz | 34.1 ms, 100.3 ms | 3 | `NOT USABLE` |
| C. 컬러 영상 | 29.8 Hz | 33.5 ms, 100.2 ms | 1 | `NOT USABLE` |

- B는 Jetson 시계로 시각을 찍은 값이다(`use_system_timestamp: true`). 장치 시계의 속도는 이 값으로 알 수 없으므로, `false`로 바꿔 한 번 더 잰다.
- B의 간격은 2.3~8.9 ms로 벌어지지만 기준(중앙값에서 50% 넘게 벗어난 비율 5% 이하) 안이다. 벗어난 비율은 0.2%였다.
- C는 60초에 프레임을 1~3번 놓쳤다. 판정 기준이 "끊김 0"이라 실패로 나온다. 깊이 카메라는 기록에만 쓰므로 지장이 없다. 영상용 기준을 따로 둘지 정한다.
- D(두 센서를 켠 채 제어 주기)의 값은 `humanoid-ws`(`arti-h1`) `docs/robot.md` 8.5장에 있다. 제어 주기와 몸통 IMU에 영향이 없었다.

