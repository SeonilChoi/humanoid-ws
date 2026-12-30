# I3: joystick-format command (interfaces.md I3). SI units, robot frame.
# After valid_for seconds the continuous values become zero and the receiver switches to stand.
uint8 SOURCE_HUMAN=0
uint8 SOURCE_BEHAVIOR=1
uint8 SOURCE_GATEWAY=2
uint8 REQUEST_NONE=0
uint8 REQUEST_WALK=1
uint8 REQUEST_STAND=2
uint8 REQUEST_ESTOP=3
uint8 REQUEST_DOCK=4
uint8 REQUEST_UNDOCK=5
uint8 REQUEST_REST=6
uint8 REQUEST_LOWEST=7
uint16 major
uint16 minor
float64 stamp
uint32 seq
uint8 source
uint8 request
float64 vx
float64 vy
float64 wz
float64 dz
float64 roll
float64 pitch
float64 yaw
float64 valid_for
