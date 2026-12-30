cmake_minimum_required(VERSION 3.8)
project(humanoid_interfaces C CXX)
find_package(ament_cmake REQUIRED)
find_package(rosidl_default_generators REQUIRED)
find_package(builtin_interfaces REQUIRED)
rosidl_generate_interfaces(${PROJECT_NAME}
  "msg/JoyCommand.msg"
  "msg/Heartbeat.msg"
  "msg/RobotStatus.msg"
  "msg/PolicySwitched.msg"
  "msg/SafetyStatus.msg"
  "msg/Speech.msg"
  DEPENDENCIES builtin_interfaces
)

# ARTI-H1 ESP32 safety link frame codec (pure C, no ROS): the one copy at the repository root (safety_frame/),
# shared with the firmware. Consumers: find_package(humanoid_interfaces) and link humanoid_interfaces::safety_frame,
# then #include "safety_frame/frame.h". The package directory is resolved first, so this also works when only this
# directory is symlinked into a workspace (REALPATH on the joined path folds ".." before following the link).
get_filename_component(HUMANOID_INTERFACES_PKG_DIR "${CMAKE_CURRENT_SOURCE_DIR}" REALPATH)
get_filename_component(SAFETY_FRAME_DIR "${HUMANOID_INTERFACES_PKG_DIR}/../../safety_frame" ABSOLUTE)
add_library(safety_frame STATIC ${SAFETY_FRAME_DIR}/frame.c)
set_target_properties(safety_frame PROPERTIES POSITION_INDEPENDENT_CODE ON)
target_include_directories(safety_frame
  PRIVATE ${SAFETY_FRAME_DIR}  # frame.c includes "frame.h"
  PUBLIC
    "$<BUILD_INTERFACE:${SAFETY_FRAME_DIR}/..>"
    "$<INSTALL_INTERFACE:include/${PROJECT_NAME}>"
)
install(FILES ${SAFETY_FRAME_DIR}/frame.h ${SAFETY_FRAME_DIR}/safety_codes.h DESTINATION include/${PROJECT_NAME}/safety_frame)
install(TARGETS safety_frame EXPORT export_safety_frame ARCHIVE DESTINATION lib)
ament_export_targets(export_safety_frame)

ament_package()
