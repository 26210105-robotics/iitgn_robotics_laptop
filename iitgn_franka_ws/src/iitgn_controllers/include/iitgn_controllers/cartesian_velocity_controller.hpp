#pragma once

#include <atomic>
#include <cstdint>
#include <mutex>
#include <string>

#include <Eigen/Dense>

#include <controller_interface/controller_interface.hpp>
#include <rclcpp/rclcpp.hpp>
#include <geometry_msgs/msg/twist.hpp>

#include <franka_semantic_components/franka_cartesian_velocity_interface.hpp>

using CallbackReturn = rclcpp_lifecycle::node_interfaces::LifecycleNodeInterface::CallbackReturn;

namespace iitgn_controllers {

class CartesianVelocityController : public controller_interface::ControllerInterface {
 public:
  [[nodiscard]] controller_interface::InterfaceConfiguration command_interface_configuration() const override;
  [[nodiscard]] controller_interface::InterfaceConfiguration state_interface_configuration() const override;
  controller_interface::return_type update(const rclcpp::Time& time,
                                           const rclcpp::Duration& period) override;

  CallbackReturn on_init() override;
  CallbackReturn on_configure(const rclcpp_lifecycle::State& previous_state) override;
  CallbackReturn on_activate(const rclcpp_lifecycle::State& previous_state) override;
  CallbackReturn on_deactivate(const rclcpp_lifecycle::State& previous_state) override;

 private:
  std::unique_ptr<franka_semantic_components::FrankaCartesianVelocityInterface>
      franka_cartesian_velocity_;

  // Subscription for external velocity commands
  rclcpp::Subscription<geometry_msgs::msg::Twist>::SharedPtr velocity_sub_;
  geometry_msgs::msg::Twist latest_twist_;      // written by the subscriber (guarded)
  std::mutex twist_mutex_;
  std::atomic<int64_t> last_cmd_ns_{0};         // steady-clock time of the last command

  // Velocity actually sent to the robot. Follows commands while they keep coming;
  // if they stop for kTimeoutS it ramps smoothly to zero (time constant kRampTauS).
  Eigen::Vector3d v_linear_{Eigen::Vector3d::Zero()};
  Eigen::Vector3d v_angular_{Eigen::Vector3d::Zero()};
  static constexpr double kTimeoutS = 0.1;
  static constexpr double kRampTauS = 0.1;

  const bool k_elbow_activated_{false};
};

}  // namespace iitgn_controllers
