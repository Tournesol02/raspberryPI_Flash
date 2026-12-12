#!/usr/bin/env python3
import json
import os
import time
from datetime import datetime

import rclpy
from rclpy.node import Node
from rclpy.qos import HistoryPolicy, QoSProfile, ReliabilityPolicy
from rosidl_runtime_py.convert import message_to_ordereddict
from rosidl_runtime_py.utilities import get_message


def _json_default(obj):
    """Sérialise les types NumPy / bytes renvoyés par rosidl_runtime_py."""
    if hasattr(obj, "tolist"):
        return obj.tolist()
    if isinstance(obj, bytes):
        return list(obj)
    return str(obj)


class MemoMoveRecorder(Node):
    def __init__(self):
        super().__init__("memomove_topic_recorder")

        self.target_topics = {
            "/vision/detected_motion": "detected_motion.jsonl",
            "/vision/pose_keypoints": "pose_keypoints.jsonl",
            "/game/stats": "game_stats.jsonl",
        }
        self.game_stats_topic = "/game/stats"
        self.recording_enabled = False

        # Création d'un dossier horodaté par session de jeu
        session_name = datetime.now().strftime("session_%Y%m%d_%H%M%S")
        self.output_dir = os.path.join("memomove_logs", session_name)
        os.makedirs(self.output_dir, exist_ok=True)

        self.start_monotonic = time.monotonic()
        self.files = {}
        self.active_subs = {}
        self.msg_counts = {topic: 0 for topic in self.target_topics}

        for topic, filename in self.target_topics.items():
            filepath = os.path.join(self.output_dir, filename)
            # buffering=1 : écriture ligne par ligne immédiate sur le disque
            self.files[topic] = open(filepath, "w", encoding="utf-8", buffering=1)

        self.get_logger().info(f"Enregistrement prêt dans : {self.output_dir}")
        self.get_logger().info("En attente de détection des topics...")

        # Découverte dynamique des topics de données et de contrôle.
        self.discovery_timer = self.create_timer(1.0, self._discover_and_subscribe)

    def _get_matching_qos(self, topic_name: str) -> QoSProfile:
        """Adapte la fiabilité (RELIABLE / BEST_EFFORT) à celle du publisher."""
        reliability = ReliabilityPolicy.RELIABLE
        pubs = self.get_publishers_info_by_topic(topic_name)
        if pubs:
            reliability = pubs[0].qos_profile.reliability

        return QoSProfile(
            reliability=reliability,
            history=HistoryPolicy.KEEP_LAST,
            depth=50,
        )

    def _discover_and_subscribe(self):
        available_topics = dict(self.get_topic_names_and_types())

        for topic in self.target_topics:
            if topic in self.active_subs:
                continue

            if topic in available_topics and available_topics[topic]:
                msg_type_str = available_topics[topic][0]
                try:
                    msg_cls = get_message(msg_type_str)
                    qos = self._get_matching_qos(topic)
                    callback = (
                        self._game_stats_callback
                        if topic == self.game_stats_topic
                        else lambda msg, t=topic: self._record_callback(t, msg)
                    )

                    sub = self.create_subscription(
                        msg_cls,
                        topic,
                        callback,
                        qos,
                    )
                    self.active_subs[topic] = sub
                    self.get_logger().info(f"Abonné à {topic} [{msg_type_str}]")
                except Exception as e:
                    self.get_logger().error(f"Erreur d'abonnement sur {topic}: {e}")

        if len(self.active_subs) == len(self.target_topics):
            self.get_logger().info("Topics de données et /game/stats actifs.")
            self.discovery_timer.cancel()

    def _game_stats_callback(self, msg):
        """N'active la capture que pendant la réponse du joueur."""
        was_recording = self.recording_enabled
        terminal_events = {"round_result", "input_timeout", "game_over", "game_finished"}
        self.recording_enabled = (
            msg.game_running
            and msg.game_state == msg.STATE_INPUT_WAIT
            and msg.event not in terminal_events
        )

        if self.recording_enabled and not was_recording:
            self.get_logger().info(
                f"Capture activée : tour joueur (manche {msg.round})."
            )
        elif was_recording and not self.recording_enabled:
            self.get_logger().info("Capture suspendue : le joueur n'est plus en phase de réponse.")

        # Le résultat de manche appartient à la réponse qui vient de se terminer.
        # On le conserve pour que le processeur puisse mesurer la réussite réelle.
        if self.recording_enabled or msg.event == "round_result":
            self._record_callback(
                self.game_stats_topic,
                msg,
                force=msg.event == "round_result",
            )

    def _record_callback(self, topic: str, msg, force: bool = False):
        if not self.recording_enabled and not force:
            return

        now_unix = time.time()
        elapsed = round(time.monotonic() - self.start_monotonic, 4)

        record = {
            "timestamp_unix": now_unix,
            "elapsed_s": elapsed,
            "data": message_to_ordereddict(msg),
        }

        self.files[topic].write(json.dumps(record, default=_json_default) + "\n")
        self.msg_counts[topic] += 1

    def close_files(self):
        for topic, f in self.files.items():
            if not f.closed:
                f.flush()
                f.close()
            self.get_logger().info(
                f"{topic} : {self.msg_counts[topic]} messages enregistrés."
            )


def main(args=None):
    rclpy.init(args=args)
    node = MemoMoveRecorder()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.close_files()
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
