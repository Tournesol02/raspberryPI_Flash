#launch server

cd /home/pi/Pi4_ros2_ws_Simon/WebPHP
bash scripts/runServer.sh network 8000 & > /dev/null


#!/bin/bash
cd /home/pi/Pi4_ros2_ws_Simon/ros2_ws
ros2 launch geicar_start geicar.launch.py


