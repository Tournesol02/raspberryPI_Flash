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

        self.start_monotonic = time.monotonic()
        self.files = {}
        self.active_subs = {}
        self.msg_counts = {topic: 0 for topic in self.target_topics}
        self.output_dir = None
        self.session_active = False
        self.logs_root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "memomove_logs")
        os.makedirs(self.logs_root, exist_ok=True)
        self.get_logger().info(f"En attente d'une partie ; dossiers : {self.logs_root}")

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
        terminal_events = {"game_over", "game_finished"}
        if msg.event == "game_started":
            self._start_session()
        elif not self.session_active and msg.game_running:
            # Tolère un démarrage manqué pendant la découverte des topics.
            self._start_session()

        was_recording = self.recording_enabled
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
        if self.session_active and (
            self.recording_enabled
            or msg.event in {"game_started", "round_result", *terminal_events}
        ):
            self._record_callback(
                self.game_stats_topic,
                msg,
                force=msg.event in {"game_started", "round_result", *terminal_events},
            )
        if msg.event in terminal_events:
            self._finish_session()

    def _start_session(self):
        if self.session_active:
            self._finish_session()
        session_name = datetime.now().strftime("partie_%Y%m%d_%H%M%S_%f")
        self.output_dir = os.path.join(self.logs_root, session_name)
        os.makedirs(self.output_dir, exist_ok=True)
        self.start_monotonic = time.monotonic()
        self.msg_counts = {topic: 0 for topic in self.target_topics}
        self.files = {
            topic: open(os.path.join(self.output_dir, filename), "w", encoding="utf-8", buffering=1)
            for topic, filename in self.target_topics.items()
        }
        self.session_active = True
        self.get_logger().info(f"Nouvelle partie : {self.output_dir}")

    def _finish_session(self):
        if not self.session_active:
            return
        self.close_files()
        self.files = {}
        self.session_active = False
        self.recording_enabled = False
        self.get_logger().info(f"Partie enregistrée : {self.output_dir}")

    def _record_callback(self, topic: str, msg, force: bool = False):
        if not self.session_active or (not self.recording_enabled and not force):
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
