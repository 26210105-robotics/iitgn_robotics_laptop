cmake_minimum_required(VERSION 3.8)
project(iitgn_controllers)

if(NOT CMAKE_CXX_STANDARD)
  set(CMAKE_CXX_STANDARD 17)
  set(CMAKE_CXX_STANDARD_REQUIRED ON)
endif()
if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()

find_package(ament_cmake REQUIRED)
find_package(controller_interface REQUIRED)
find_package(pluginlib REQUIRED)
find_package(rclcpp REQUIRED)
find_package(rclcpp_action REQUIRED)
find_package(rclcpp_lifecycle REQUIRED)
find_package(std_msgs REQUIRED)
find_package(std_srvs REQUIRED)
find_package(sensor_msgs REQUIRED)
find_package(geometry_msgs REQUIRED)
find_package(franka_msgs REQUIRED)
find_package(franka_semantic_components REQUIRED)
find_package(realtime_tools REQUIRED)
find_package(Eigen3 REQUIRED)

# ---------------------------------------------------------------------------
# Controller plugins (loaded by ros2_control's controller_manager)
# ---------------------------------------------------------------------------
add_library(${PROJECT_NAME} SHARED
  src/joint_velocity_controller.cpp
  src/joint_position_controller.cpp
  src/cartesian_velocity_controller.cpp
  src/impedance_controller.cpp
  src/gripper_topic_controller.cpp
  src/move_to_start_controller.cpp
  src/motion_generator.cpp
  src/cartesian_impedance_controller.cpp     # = spring_controller
)
target_include_directories(${PROJECT_NAME} PUBLIC
  $<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>
  $<INSTALL_INTERFACE:include>
)
target_link_libraries(${PROJECT_NAME} Eigen3::Eigen)
ament_target_dependencies(${PROJECT_NAME}
  controller_interface
  pluginlib
  rclcpp
  rclcpp_action
  rclcpp_lifecycle
  std_msgs
  std_srvs
  sensor_msgs
  geometry_msgs
  franka_msgs
  franka_semantic_components
  realtime_tools
)
pluginlib_export_plugin_description_file(controller_interface iitgn_controllers.xml)

# ---------------------------------------------------------------------------
# Helper nodes (run with: ros2 run iitgn_controllers <name>)
# ---------------------------------------------------------------------------
add_executable(wrist_torque_publisher src/wrist_torque_publisher.cpp)
ament_target_dependencies(wrist_torque_publisher rclcpp std_msgs franka_msgs)

add_executable(loadcell_publisher src/loadcell_publisher.cpp)
ament_target_dependencies(loadcell_publisher rclcpp std_msgs)

install(TARGETS wrist_torque_publisher loadcell_publisher
  DESTINATION lib/${PROJECT_NAME})

# ---------------------------------------------------------------------------
# Install
# ---------------------------------------------------------------------------
install(TARGETS ${PROJECT_NAME}
  ARCHIVE DESTINATION lib
  LIBRARY DESTINATION lib
  RUNTIME DESTINATION bin
)
install(DIRECTORY include/ DESTINATION include)

ament_export_include_directories(include)
ament_export_libraries(${PROJECT_NAME})
ament_export_dependencies(
  controller_interface pluginlib rclcpp rclcpp_action rclcpp_lifecycle
  std_msgs std_srvs sensor_msgs geometry_msgs franka_msgs
  franka_semantic_components realtime_tools Eigen3
)
ament_package()
