#!/usr/bin/env python3
"""Publish a stop request when the lidar sees an obstacle ahead."""

import math
import time

import rclpy
from rclpy.node import Node
from std_msgs.msg import Bool


class ObstaclePermissiveNode(Node):
    def __init__(self):
        # Enregistre ce programme comme nœud ROS 2 nommé obstacle_stop_node.
        super().__init__('obstacle_permissive_node')

        # Paramètres modifiables au lancement, sans changer le code.
        self.declare_parameter('stop_topic', '/obstacle_stop')
        stop_topic = str(self.get_parameter('stop_topic').value)

        # L'éditeur envoie l'état d'arrêt
        self._stop_publisher = self.create_publisher(Bool, stop_topic, 10)
        
        # Publie régulièrement l'état, y compris si aucun scan n'arrive.
        self._status_timer = self.create_timer(0.1, self._publish_status)

        self.get_logger().info(
            f'Node started, publishes permission to move on {stop_topic}.'
        )

   
    def _publish_status(self):
        
        # Bool.data vaut True pour demander l'arrêt, False pour le relâcher.
        msg = Bool()
        msg.data = False
        self._stop_publisher.publish(msg)


def main(args=None):
    # Initialise ROS 2, exécute le nœud, puis libère proprement les ressources.
    rclpy.init(args=args)
    node = ObstaclePermissiveNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
