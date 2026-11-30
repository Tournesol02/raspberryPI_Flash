ssh:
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


Game session manager.

Terminal 1 - initialize game:
ros2 run game_ai game_manager_node

Terminal 2 - observe sequence:
ros2 topic echo /game/sequence

Terminal 3 - play game:
#Start and restart
ros2 service call /game/start std_srvs/srv/Trigger "{}"
#Send sequence
ros2 topic pub --once /game/player_input std_msgs/msg/Int32MultiArray "{data: [2]}" 
ros2 topic pub --once /game/player_input std_msgs/msg/Int32MultiArray "{data: [2, 4]}"
... 
#Send move to perform to autonomous node
ros2 topic pub --once /autonomous_command  interfaces/msg/AutonomousCommand "{movetype: 1, movement_done: false}"



Current tree of files:

ros2_ws/src/autonomous_driving/
│
├── CMakeLists.txt
├── package.xml
│
└── src/
    ├── autonomous_driving.cpp
    └── self_driving.cpp

How to cross compile:
RaspberryPI 4:
Architecture: arm64
ROS 2: Humble
GCC: 11.4.0
Platform: Ubuntu 22.04 base

PC Brage:
Architecture: x86_64
Debian architecture: amd64	
Ubuntu base: 24.04
ROS 2: Jazzy	
GCC: 13.3