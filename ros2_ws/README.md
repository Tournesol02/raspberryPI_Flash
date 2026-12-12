##################################################################################################
FIRST PART DESCRIBES HOW TO COMPILE SOURCODE FROM THE ROS2 REPOSITORY
SECOND PART DESCRIBES HOW TO EXECUTE THE CODE IF YOU WANT TO DEBUG OR RUN THE WHOLE ROS2 CONFUNDRUM
##################################################################################################

###################################################
Part 1: How to compile the code on the RaspberryPi4
###################################################

# This file describes the main steps to compile the ros2_ws on the Raspberry
**The raspberry Pi does not have the resources to compile the whole workspace at the same time.** It is better to compile the packages one by one (some packages can take 20 minutes to compile..)\
**In any case, the first package to compile is the "interfaces" package** because the other packages depend on it.\
**The compilation must ALWAYS be launched at the workspace root (~/ros2_ws)**

Syntax of the compilation command (```colcon build```):
* ```colcon build``` to compile all the workspace
* ```colcon build --packages-select "NameOfThePackage"```

1. Compilation of the "interfaces" package
```sh
cd ~/ros2_ws
colcon build --packages-select interfaces
```

2. Then, you can compile the other packages:
```sh
cd ~/ros2_ws
colcon build --packages-select carla_msgs
colcon build --packages-select can
colcon build --packages-select joystick
colcon build --packages-select car_control
colcon build --packages-select imu_tools
colcon build --packages-select imu_filter_madgwick
colcon build --packages-select imu_complementary_filter
colcon build --packages-select simulation
colcon build --packages-select system_check
colcon build --packages-select autonomous_driving
colcon build --packages-select game_ai
colcon build --packages-select obstacle_stop
```

3. After the compilation, you have to source the ros environment:
```sh
Pour nous: source ~/Pi4_ros2_ws_Simon/ros2_ws/install/local_setup.bash

source ~/ros2_ws/install/local_setup.bash
source /opt/ros/humble/setup.bash
```
#############################################
PART2: How to execute the code and what to do.
#############################################

ssh into the pi:
cd ~/ros2_ws

colcon build --packages-up-to <your_package_name>

source install/setup.bash


J'arrive pas avec geivar.launch.py... Faut demander à Raph
ros2 run can can_rx_node
ros2 run can can_tx_node
ros2 run obstacle_stop obstacle_stop_node
ros2 run autonomous_driving autonomous_driving_node

Envoyer un mouvement: ros2 topic pub --once /autonomous_command interfaces/msg/AutonomousCommand "{movetype: 1, movement_done: false}"

Pour montrer que le ack passe:
ros2 topic echo /movement_ack


"""Game session manager."""

""""Terminal 1 - initialize game"""
""""ros2 run game_ai game_manager_node"""

""""Terminal 2 - observe sequence"""
""""ros2 topic echo /game/sequence"""

""""Terminal 3 - play game"""
#Start and restart
""""ros2 service call /game/start std_srvs/srv/Trigger "{}" """
#Send sequence
""""ros2 topic pub --once /game/player_input std_msgs/msg/Int32MultiArray "{data: [2]}" """
""""ros2 topic pub --once /game/player_input std_msgs/msg/Int32MultiArray "{data: [2, 4]}" """
"""" ... """
#Send move to perform to autonomous node
""""ros2 topic pub --once /autonomous_command  interfaces/msg/AutonomousCommand "{movetype: 1, movement_done: false}" 

Pour lancer:
ros2 launch geicar_start geicar.launch.py


