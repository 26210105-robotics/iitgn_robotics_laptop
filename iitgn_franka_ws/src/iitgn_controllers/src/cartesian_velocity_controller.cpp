#include <iitgn_controllers/cartesian_velocity_controller.hpp>
#include <iitgn_controllers/default_robot_behavior_utils.hpp>

#include <Eigen/Eigen>

#include <algorithm>
#include <chrono>
#include <cmath>

namespace iitgn_controllers {

controller_interface::InterfaceConfiguration
CartesianVelocityController::command_interface_configuration() const {
  controller_interface::InterfaceConfiguration config;
  config.type = controller_interface::interface_configuration_type::INDIVIDUAL;
  config.names = franka_cartesian_velocity_->get_command_interface_names();
  return config;
}

controller_interface::InterfaceConfiguration
CartesianVelocityController::state_interface_configuration() const {
  return controller_interface::InterfaceConfiguration{
      controller_interface::interface_configuration_type::NONE};
}

namespace {
int64_t steady_now_ns() {
  return std::chrono::duration_cast<std::chrono::nanoseconds>(
             std::chrono::steady_clock::now().time_since_epoch())
      .count();
}
}  // namespace

controller_interface::return_type CartesianVelocityController::update(
    const rclcpp::Time&,  // unused
    const rclcpp::Duration& period) {

  const double age_s = (steady_now_ns() - last_cmd_ns_.load()) * 1e-9;
  if (age_s < kTimeoutS) {
    // Fresh command: use it as sent (copy under the lock; skip if the
    // subscriber holds it right now - keeps last cycle's value).
    std::unique_lock<std::mutex> lock(twist_mutex_, std::try_to_lock);
    if (lock.owns_lock()) {
      v_linear_  << latest_twist_.linear.x, latest_twist_.linear.y, latest_twist_.linear.z;
      v_angular_ << latest_twist_.angular.x, latest_twist_.angular.y, latest_twist_.angular.z;
    }
  } else {
    // Commands stopped (script ended or crashed): ramp to zero instead of
    // moving forever at the last velocity.
    const double dt = std::clamp(period.seconds(), 1e-4, 1e-2);
    const double decay = std::exp(-dt / kRampTauS);
    v_linear_ *= decay;
    v_angular_ *= decay;
    if (v_linear_.norm() < 1e-5 && v_angular_.norm() < 1e-5) {
      v_linear_.setZero();
      v_angular_.setZero();
    }
  }

  const Eigen::Vector3d cartesian_linear_velocity = v_linear_;
  const Eigen::Vector3d cartesian_angular_velocity = v_angular_;

  if (franka_cartesian_velocity_->setCommand(cartesian_linear_velocity,
                                             cartesian_angular_velocity)) {
    return controller_interface::return_type::OK;
  } else {
    RCLCPP_FATAL(get_node()->get_logger(),
                 "Set command failed. Did you activate the elbow command interface?");
    return controller_interface::return_type::ERROR;
  }
}

CallbackReturn CartesianVelocityController::on_init() {
  return CallbackReturn::SUCCESS;
}

CallbackReturn CartesianVelocityController::on_configure(
    const rclcpp_lifecycle::State&) {

  franka_cartesian_velocity_ =
      std::make_unique<franka_semantic_components::FrankaCartesianVelocityInterface>(k_elbow_activated_);

  // Set default collision behavior for Franka
  auto client = get_node()->create_client<franka_msgs::srv::SetFullCollisionBehavior>(
      "service_server/set_full_collision_behavior");
  auto request = iitgn_controllers::DefaultRobotBehavior::getDefaultCollisionBehaviorRequest();

  auto future_result = client->async_send_request(request);
  future_result.wait_for(std::chrono::milliseconds(1000));

  auto success = future_result.get();
  if (!success) {
    RCLCPP_FATAL(get_node()->get_logger(), "Failed to set default collision behavior.");
    return CallbackReturn::ERROR;
  } else {
    RCLCPP_INFO(get_node()->get_logger(), "Default collision behavior set.");
  }

  // Subscribe to external velocity commands
  velocity_sub_ = get_node()->create_subscription<geometry_msgs::msg::Twist>(
      "cartesian_velocity_command", 10,
      [this](const geometry_msgs::msg::Twist::SharedPtr msg) {
        std::lock_guard<std::mutex> lock(twist_mutex_);
        latest_twist_ = *msg;
        last_cmd_ns_.store(steady_now_ns());
      });

  return CallbackReturn::SUCCESS;
}

CallbackReturn CartesianVelocityController::on_activate(
    const rclcpp_lifecycle::State&) {
  franka_cartesian_velocity_->assign_loaned_command_interfaces(command_interfaces_);
  {
    std::lock_guard<std::mutex> lock(twist_mutex_);
    latest_twist_ = geometry_msgs::msg::Twist();  // Zero velocity at startup
  }
  last_cmd_ns_.store(0);
  v_linear_.setZero();
  v_angular_.setZero();
  return CallbackReturn::SUCCESS;
}

controller_interface::CallbackReturn CartesianVelocityController::on_deactivate(
    const rclcpp_lifecycle::State&) {
  franka_cartesian_velocity_->release_interfaces();
  return CallbackReturn::SUCCESS;
}

}  // namespace iitgn_controllers

#include "pluginlib/class_list_macros.hpp"
PLUGINLIB_EXPORT_CLASS(iitgn_controllers::CartesianVelocityController,
                       controller_interface::ControllerInterface)
