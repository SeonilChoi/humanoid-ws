# I3: controller (or simulated robot) status.
uint8 MODE_AUTONOMOUS=0
uint8 MODE_JOYSTICK=1
uint8 STOP_NONE=0
uint8 STOP_PROTECTIVE=1
uint8 STOP_EMERGENCY=2
uint16 major
uint16 minor
float64 stamp
uint32 seq
uint8 mode
uint8 policy            # JoyCommand REQUEST_* value of the running policy
uint8 stop_level
bool switching          # a policy switch is in progress
bool fallen
bool pose_settled       # stand pose reached the commanded pose
bool watchdog_tripped   # commands stopped because the commander's heartbeat was lost
uint32 last_command_seq
float64 cmd_vx          # walk command being executed
float64 cmd_vy
float64 cmd_wz
float64 meas_vx         # measured base velocity, robot frame
float64 meas_vy
float64 meas_wz
float64 battery_soc     # 0..1, negative = unknown
