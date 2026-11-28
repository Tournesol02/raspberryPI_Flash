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
