#!/usr/bin/env python3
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
""""ros2 topic pub --once /autonomous_command  interfaces/msg/AutonomousCommand "{movetype: 1, movement_done: false}" """
import json
from pathlib import Path
import random

import rclpy
from rclpy.node import Node
from std_msgs.msg import Bool, Int32MultiArray, Int32
from std_srvs.srv import Trigger
from interfaces.msg import AutonomousCommand, DetectedMotion, GameStats

print("\n" + "#" * 80 + "\n### C'EST BIEN CE GAME_MANAGER_NODE.PY QUI SE LANCE ###\n" + "#" * 80 + "\n", flush=True)

STATE_GAME_OFF = 0
STATE_SEQUENCE_PLAYING = 1
STATE_INPUT_WAIT = 2
STATE_GAME_SUCCESS = 3
STATE_GAME_FAILURE = 4

MAX_STEP_ID = 7

STEP_MAPPING = {
    "MARCHE_AVANT": 1,
    "MARCHE_ARRIERE": 2,
    "PAS_DROIT": 3,
    "PAS_GAUCHE": 4,
    "BRAS_GAUCHE_LEVE": 5,
    "BRAS_DROIT_LEVE": 6,
    "DEUX_BRAS_LEVES": 7,
}

# Mouvement opposé attendu en phase 2 pour "fermer" un pas/mouvement.
# Pour les bras (5, 6, 7), on autorise l'opposé s'il existe ou n'importe quel autre mouvement de STEP_MAPPING
# afin de rester tolérant si la caméra détecte un retour différent.
OPPOSITE_MOVE = {
    1: 2,  # MARCHE_AVANT -> MARCHE_ARRIERE
    2: 1,  # MARCHE_ARRIERE -> MARCHE_AVANT
    3: 4,  # PAS_DROIT -> PAS_GAUCHE
    4: 3,  # PAS_GAUCHE -> PAS_DROIT
    5: 6,  # BRAS_GAUCHE_LEVE -> BRAS_DROIT_LEVE (ou autre mouvement != 5)
    6: 5,  # BRAS_DROIT_LEVE -> BRAS_GAUCHE_LEVE (ou autre mouvement != 6)
    7: 1,  # DEUX_BRAS_LEVES -> autre mouvement != 7
}

JSON_MOVEMENT_TO_STEP_ID = {
    "pas_avant": STEP_MAPPING["MARCHE_AVANT"],
    "pas_arriere": STEP_MAPPING["MARCHE_ARRIERE"],
    "pas_droite": STEP_MAPPING["PAS_DROIT"],
    "pas_gauche": STEP_MAPPING["PAS_GAUCHE"],
    "bras_gauche_leve": STEP_MAPPING["BRAS_GAUCHE_LEVE"],
    "bras_droit_leve": STEP_MAPPING["BRAS_DROIT_LEVE"],
    "deux_bras_leves": STEP_MAPPING["DEUX_BRAS_LEVES"],
}


class GameManagerNode(Node):
    MAX_STEPS = 4
    MAX_SEQUENCE_REPLAYS = 1         # Nombre max de rejeux de la séquence avant GAME OVER
    INPUT_BASE_TIME_SECONDS = 5.0
    INPUT_EXTRA_TIME_PER_STEP_SECONDS = 2.0

    # --- PARAMÈTRES DE SÉVÉRITÉ (TOLÉRANCE ASSOUPLIE POUR TEST) ---
    MIN_CONFIDENCE = 0.60            # Seuil minimal de confiance IA
    MOVE_VOTE_WINDOW = 4             # Fenêtre glissante sur les dernières prédictions
    REQUIRED_PHASE1_VOTES = 1        # Votes requis pour détecter le début du mouvement
    REQUIRED_PHASE2_VOTES = 1        # Votes requis pour détecter le mouvement de fermeture/retour

    def __init__(self):
        super().__init__('game_manager_node')

        self.settings_path = self._resolve_settings_path()
        self.max_steps = self.MAX_STEPS
        self.first_round_time = self.INPUT_BASE_TIME_SECONDS
        self.time_added_per_round = self.INPUT_EXTRA_TIME_PER_STEP_SECONDS
        self._weighted_move_ids = list(range(1, MAX_STEP_ID + 1))
        self._move_weights = [1.0] * MAX_STEP_ID

        # attrib related to sequence
        self.sequence = []
        self.performed_sequence = []
        self.played_moves = []
        self.index_of_expected = 0
        self.playback_index = 0
        self.replay_count = 0

        # attrib related to timing
        self.input_start_time = None
        self.input_elapsed_seconds = 0.0
        self.input_time_limit_seconds = self.INPUT_BASE_TIME_SECONDS
        self._playback_timer = None
        self._result_pause_timer = None

        # attrib related to states
        self.game_running = False
        self.autonomous_ack = False
        self.waiting_for_input = False
        self.playing_sequence = False
        self.game_state = STATE_GAME_OFF

        # other attrib
        self._pending_result_correct = False
        self._pending_result_input = []

        # filtres de détection + machine à 2 phases (phase 1: mouvement attendu, phase 2: fermeture)
        self.step_phase = 1              # 1 = attend le mouvement attendu, 2 = attend le mouvement de fermeture
        self.candidate_move = None
        self.candidate_count = 0
        self.candidate_frames = []

        # Publish current sequence: [1], [1, 4], [1, 4, 2], ...
        self.sequence_publisher = self.create_publisher(
            Int32MultiArray, '/game/sequence', 10
        )

        # Evaluate player answer.
        self.state_publisher = self.create_publisher(
            Int32, '/game/state', 10
        )

        # Structured game events for the statistics pipeline.
        self.stats_publisher = self.create_publisher(
            GameStats, '/game/stats', 10
        )

        # Receive player list
        self.player_subscription = self.create_subscription(
            Int32MultiArray,
            '/game/player_input',
            self.service_verify_player_sequence,
            10,
        )

        # Starts or restart game.
        self.start_service = self.create_service(
            Trigger, '/game/start', self.service_start_game
        )

        self.command_publisher = self.create_publisher(
            AutonomousCommand,
            '/autonomous_command',
            10
        )

        self.ack_autonomous = self.create_subscription(
            AutonomousCommand,
            '/movement_ack',
            self.recv_autonomous_ack,
            10
        )

        self.ai_data_flow = self.create_subscription(
            DetectedMotion,
            '/vision/detected_motion',
            self.get_ai_prediction,
            10
        )

        self.ready_publisher = self.create_publisher(
            Bool,
            '/game/ready_for_input',
            10
        )

        self.state_timer = self.create_timer(0.1, self.publish_game_state)

        self.get_logger().info('Game manager ready. Call /game/start or wave right hand (SALUT_MAIN_DROITE).')

    def _reset_detection_filters(self, reset_phase=False):
        self.candidate_move = None
        self.candidate_count = 0
        self.candidate_frames = []
        if reset_phase:
            self.step_phase = 1

    def _is_valid_closing_move(self, expected_move, detected_move):
        """Vérifie si detected_move referme bien expected_move en phase 2."""
        opposite = OPPOSITE_MOVE.get(expected_move)
        # Pour les déplacements au sol (1..4), on accepte l'opposé direct (ex: pas droit -> pas gauche, avant -> arrière).
        if expected_move in (1, 2, 3, 4):
            return detected_move == opposite
        # Pour les mouvements de bras (5..7), on accepte l'opposé ou tout autre mouvement connu différent du geste en cours.
        return detected_move == opposite or detected_move != expected_move

    def load_game_settings(self):
        """Charge et actualise les paramètres de jeu depuis effective_game_settings.json."""
        total_steps = self.MAX_STEPS
        first_round_time = self.INPUT_BASE_TIME_SECONDS
        time_added_per_round = self.INPUT_EXTRA_TIME_PER_STEP_SECONDS
        weighted_ids = list(range(1, MAX_STEP_ID + 1))
        weights = [1.0] * MAX_STEP_ID

        try:
            with self.settings_path.open("r", encoding="utf-8") as f:
                data = json.load(f)

            if isinstance(data.get("total_steps"), int) and data["total_steps"] > 0:
                total_steps = data["total_steps"]

            if isinstance(data.get("first_round_time"), (int, float)) and data["first_round_time"] > 0:
                first_round_time = float(data["first_round_time"])

            if isinstance(data.get("time_added_per_round"), (int, float)) and data["time_added_per_round"] >= 0:
                time_added_per_round = float(data["time_added_per_round"])

            movements = data.get("movements", {})
            parsed_ids = []
            parsed_weights = []

            if isinstance(movements, dict):
                for raw_name, raw_weight in movements.items():
                    key = str(raw_name).strip().lower()
                    step_id = JSON_MOVEMENT_TO_STEP_ID.get(key)
                    if step_id is None:
                        self.get_logger().warn(f"Mouvement inconnu dans les paramètres JSON : '{raw_name}'")
                        continue
                    try:
                        w = float(raw_weight)
                    except (TypeError, ValueError):
                        w = 0.0
                    if w > 0.0:
                        parsed_ids.append(step_id)
                        parsed_weights.append(w)

            if parsed_ids:
                weighted_ids = parsed_ids
                weights = parsed_weights
            else:
                self.get_logger().warn(
                    "Aucun mouvement avec un poids > 0 dans effective_game_settings.json ; "
                    "conservation de tous les mouvements actifs par défaut."
                )

            self.get_logger().info(
                f"Paramètres chargés ({self.settings_path}) : "
                f"total_steps={total_steps}, first_round_time={first_round_time}s, "
                f"time_added_per_round={time_added_per_round}s, mouvements={list(zip(weighted_ids, weights))}"
            )

        except FileNotFoundError:
            self.get_logger().warn(
                f"Fichier de configuration introuvable ({self.settings_path}). Utilisation des valeurs par défaut."
            )
        except (OSError, json.JSONDecodeError) as exc:
            self.get_logger().error(
                f"Erreur lors de la lecture de {self.settings_path} : {exc}. Utilisation des valeurs par défaut."
            )

        self.max_steps = total_steps
        self.first_round_time = first_round_time
        self.time_added_per_round = time_added_per_round
        self._weighted_move_ids = weighted_ids
        self._move_weights = weights

    def _elapsed_input_s(self):
        if self.input_start_time is None:
            return None
        return round(
            (self.get_clock().now() - self.input_start_time).nanoseconds / 1_000_000_000,
            4,
        )

    def publish_stat(self, event_type, **extra):
        """Publish one structured statistics event on /game/stats."""
        now_ns = self.get_clock().now().nanoseconds
        message = GameStats()
        message.timestamp_ros_s = round(now_ns / 1_000_000_000, 6)
        message.event = event_type
        message.game_running = self.game_running
        message.game_state = self.game_state
        message.round = len(self.sequence)
        message.replay_count = self.replay_count
        message.max_replays = self.MAX_SEQUENCE_REPLAYS
        message.step_index = self.index_of_expected
        message.sequence = list(self.sequence)
        message.performed_sequence = list(self.performed_sequence)
        message.played_moves = list(self.played_moves)

        optional_fields = {
            'new_move': ('has_new_move', 'new_move'),
            'correct': ('has_correct', 'correct'),
            'expected_move': ('has_expected_move', 'expected_move'),
            'detected_move': ('has_detected_move', 'detected_move'),
            'confidence': ('has_confidence', 'confidence'),
            'reaction_time_s': ('has_reaction_time', 'reaction_time_s'),
            'elapsed_s': ('has_elapsed', 'elapsed_s'),
            'time_limit_s': ('has_time_limit', 'time_limit_s'),
            'completed_rounds': ('has_completed_rounds', 'completed_rounds'),
        }
        for source_field, (presence_field, message_field) in optional_fields.items():
            if source_field in extra and extra[source_field] is not None:
                setattr(message, presence_field, True)
                setattr(message, message_field, extra[source_field])

        for field in ('expected_sequence', 'player_input', 'last_input'):
            if field in extra and extra[field] is not None:
                setattr(message, field, list(extra[field]))

        for field in ('source', 'reason'):
            if field in extra and extra[field] is not None:
                setattr(message, field, str(extra[field]))

        self.stats_publisher.publish(message)

    def _log_game_over(self):
        banner = (
            "\n"
            "============================================================\n"
            "                     GAME OVER !                            \n"
            f"   Nombre maximal de rejeux atteint ({self.MAX_SEQUENCE_REPLAYS}/{self.MAX_SEQUENCE_REPLAYS})\n"
            "   Faites SALUT_MAIN_DROITE pour lancer une nouvelle partie\n"
            "           bon courage !                                   \n"
            "============================================================"
        )
        self.get_logger().error(banner)

    # Start or restart the game from the /game/start service.
    def service_start_game(self, request, response):
        self.start_game()
        response.success = True
        response.message = 'Game started. First sequence published.'
        return response

    # Start or restart the game after the start gesture is detected.
    def start_game(self):
        self.load_game_settings()
        self.sequence = []
        self.replay_count = 0
        self.game_running = True
        self.waiting_for_input = False
        self.playing_sequence = False
        self.input_start_time = None
        self._reset_detection_filters(reset_phase=True)
        self.publish_stat('game_started')
        self.run_game()

    # Append a random movement and play the complete sequence.
    def add_move(self):
        self.sequence.append(self.get_step())
        self.replay_count = 0

        message = Int32MultiArray()
        message.data = self.sequence.copy()
        self.sequence_publisher.publish(message)

        self.get_logger().info(
            f'Round {len(self.sequence)} - sequence: {self.sequence}'
        )
        self.publish_stat('round_started', new_move=self.sequence[-1])
        self.begin_playback()

    # start to play a new sequence
    def begin_playback(self):
        self.waiting_for_input = False
        self.playing_sequence = True
        self.performed_sequence = []
        self.played_moves = []
        self.playback_index = 0
        self.index_of_expected = 0
        self.input_start_time = None
        self._reset_detection_filters(reset_phase=True)

        self.ready_publisher.publish(Bool(data=False))
        self.set_game_state(STATE_SEQUENCE_PLAYING)
        self.publish_next_move()

    # publish a move and goto the next one
    def publish_next_move(self):
        if self.playback_index >= len(self.sequence):
            return

        move = self.sequence[self.playback_index]
        self.publish_move_to_perform(move)
        self.autonomous_ack = False
        self.playback_index += 1
        self.get_logger().info(
            f'Playing move {self.playback_index}/{len(self.sequence)}: {move}'
        )

    # recv acknowledgement from autonomous node
    def recv_autonomous_ack(self, message):
        if self.playing_sequence and message.movement_done:
            self.autonomous_ack = True
            self.get_logger().info('Ack received from autonomous')

    def get_ai_prediction(self, message):
        current_move = None
        if (
            self.game_running
            and self.waiting_for_input
            and message.person_detected
            and message.confidence >= self.MIN_CONFIDENCE
        ):
            # Priorité à l'événement dynamique, puis à la marche et à la posture.
            for field in (message.dynamic_event, message.walk, message.posture):
                if field in STEP_MAPPING:
                    current_move = STEP_MAPPING[field]
                    break
        if self.game_running:
            self.get_logger().info(
                f"[AI] wait={self.waiting_for_input} person={message.person_detected} "
                f"conf={message.confidence:.2f} walk={message.walk} post={message.posture} "
                f"dyn={message.dynamic_event} phase={self.step_phase} "
                f"move={current_move if self.waiting_for_input else 'N/A'} "
                f"cnt={self.candidate_count}"
            )

        # Démarrage ou relance après GAME OVER via le geste de salut
        if (
            message.person_detected
            and message.confidence >= self.MIN_CONFIDENCE
            and message.dynamic_event == 'SALUT_MAIN_DROITE'
            and not self.game_running
        ):
            self.get_logger().info('Start gesture detected. Starting the game.')
            self.start_game()
            return

        if not (self.game_running and self.waiting_for_input):
            return

        if current_move is None:
            return

        # Vote temporel glissant sur les dernières frames détectées
        self.candidate_frames.append(current_move)
        self.candidate_frames = self.candidate_frames[-self.MOVE_VOTE_WINDOW:]
        self.candidate_move = current_move
        self.candidate_count = self.candidate_frames.count(current_move)

        expected_move = self.sequence[self.index_of_expected]

        if self.step_phase == 1:
            # Phase 1 : on attend le début du mouvement attendu
            if current_move == expected_move and self.candidate_count >= self.REQUIRED_PHASE1_VOTES:
                self.step_phase = 2
                self._reset_detection_filters(reset_phase=False)
                self.get_logger().info(
                    f"[Phase 1 OK] Mouvement {expected_move} détecté "
                    f"(étape {self.index_of_expected + 1}/{len(self.sequence)}). "
                    f"En attente du mouvement de fermeture (ex: {OPPOSITE_MOVE.get(expected_move)})..."
                )
            elif current_move != expected_move:
                # Si un autre mouvement apparaît nettement avant la fermeture, on loggue sans casser le temps restant
                self.get_logger().debug(
                    f"[Phase 1] Détecté {current_move}, attendu {expected_move}"
                )

        elif self.step_phase == 2:
            # Phase 2 : on attend le mouvement de fermeture/retour pour valider le coup complet
            if self._is_valid_closing_move(expected_move, current_move):
                if self.candidate_count >= self.REQUIRED_PHASE2_VOTES:
                    self.evaluate_confirmed_move(expected_move, float(message.confidence))

    def evaluate_confirmed_move(self, confirmed_move, confidence=None):
        expected_move = self.sequence[self.index_of_expected]
        elapsed_s = self._elapsed_input_s()

        if confirmed_move == expected_move:
            self.played_moves.append(confirmed_move)
            self.performed_sequence.append(confirmed_move)
            self.index_of_expected += 1
            self._reset_detection_filters(reset_phase=True)
            self.get_logger().info(
                f'Mouvement {confirmed_move} validé (phase 1+2 OK) '
                f'({self.index_of_expected}/{len(self.sequence)})'
            )
            self.publish_stat(
                'move_correct',
                expected_move=expected_move,
                detected_move=confirmed_move,
                confidence=confidence,
                reaction_time_s=elapsed_s,
            )

            if len(self.performed_sequence) == len(self.sequence):
                self.input_start_time = None
                self.verify_player_sequence()
        else:
            self.get_logger().warn(
                f'Mauvais mouvement détecté : {confirmed_move} (attendu : {expected_move})'
            )
            self.publish_stat(
                'move_wrong',
                expected_move=expected_move,
                detected_move=confirmed_move,
                confidence=confidence,
                reaction_time_s=elapsed_s,
            )
            self._reset_detection_filters(reset_phase=True)

    # check if player succeed to perform the whole step
    def check_success(self):
        return (
            len(self.performed_sequence) == len(self.sequence)
            and self.played_moves == self.sequence
        )

    # called when deadline was reached or when player did enough steps.
    def verify_player_sequence(self):
        self.waiting_for_input = False
        self._reset_detection_filters(reset_phase=True)
        correct = self.check_success()
        self.publish_stat(
            'round_result',
            correct=correct,
            expected_sequence=list(self.sequence),
            player_input=list(self.played_moves),
        )
        self.schedule_result_transition(correct, self.played_moves.copy())

    # Check the player input topic after the full sequence was played.
    # should be used only for test
    def service_verify_player_sequence(self, message):
        if not self.game_running:
            self.get_logger().warn('No active game. Call /game/start first.')
            return
        if not self.waiting_for_input:
            self.get_logger().warn('Sequence is not ready for player input yet.')
            return

        self.waiting_for_input = False
        self._reset_detection_filters(reset_phase=True)
        player_input = list(message.data)
        correct = player_input == self.sequence
        self.publish_stat(
            'round_result',
            source='player_input_topic',
            correct=correct,
            expected_sequence=list(self.sequence),
            player_input=player_input,
        )
        self.schedule_result_transition(correct, player_input)

    # Publish the result, then wait two seconds before continuing.
    def schedule_result_transition(self, correct, player_input):
        self._pending_result_correct = correct
        self._pending_result_input = player_input
        if correct:
            self.set_game_state(STATE_GAME_SUCCESS)
        else:
            self.set_game_state(STATE_GAME_FAILURE)

        if self._result_pause_timer is not None:
            self._result_pause_timer.cancel()
        self._result_pause_timer = self.create_timer(
            2.0, self.finish_result_pause
        )

    # Continue the game after the result has been shown for two seconds.
    def finish_result_pause(self):
        if self._result_pause_timer is not None:
            self._result_pause_timer.cancel()
            self._result_pause_timer = None

        if not self._pending_result_correct:
            if self.replay_count >= self.MAX_SEQUENCE_REPLAYS:
                self.game_running = False
                self.waiting_for_input = False
                self.playing_sequence = False
                self.input_start_time = None
                self._reset_detection_filters(reset_phase=True)
                self.ready_publisher.publish(Bool(data=False))
                self.set_game_state(STATE_GAME_OFF)
                self._log_game_over()
                self.publish_stat(
                    'game_over',
                    reason='max_replays_reached',
                    last_input=list(self._pending_result_input),
                )
                return

            self.replay_count += 1
            self.get_logger().warn(
                f'Incorrect sequence: {self._pending_result_input}. '
                f'Expected {len(self.sequence)} moves. '
                f'Replaying sequence ({self.replay_count}/{self.MAX_SEQUENCE_REPLAYS}).'
            )
            self.publish_stat(
                'sequence_replay',
                last_input=list(self._pending_result_input),
            )
            self.begin_playback()
            return

        self.get_logger().info('Correct sequence!')

        if len(self.sequence) >= self.max_steps:
            self.game_running = False
            self.waiting_for_input = False
            self.playing_sequence = False
            self.input_start_time = None
            self._reset_detection_filters(reset_phase=True)
            self.ready_publisher.publish(Bool(data=False))
            self.set_game_state(STATE_GAME_OFF)
            self.publish_stat('game_finished', completed_rounds=len(self.sequence))
            self.get_logger().info(f"Game finished: {self.max_steps} rounds completed!")
            return

        self.add_move()  # only after right answer.

    # publish towards Screen node if step was correctly done or not
    def set_game_state(self, state):
        self.game_state = state

    # publish game state towards Screen node
    def publish_game_state(self):
        self.state_publisher.publish(Int32(data=self.game_state))

    # Start the first round and service acknowledgements asynchronously.
    def run_game(self):
        self.add_move()
        if hasattr(self, '_playback_timer') and self._playback_timer is not None:
            self._playback_timer.cancel()
        self._playback_timer = self.create_timer(0.05, self.advance_playback)

    def advance_playback(self):
        if self.waiting_for_input and self.input_start_time is not None:
            self.input_elapsed_seconds = (
                self.get_clock().now() - self.input_start_time
            ).nanoseconds / 1_000_000_000
            if self.input_elapsed_seconds >= self.input_time_limit_seconds:
                self.get_logger().info(
                    f'Input time elapsed: {self.input_elapsed_seconds:.1f}s. '
                    f'Limit was {self.input_time_limit_seconds:.1f}s. '
                    'Checking the performed sequence.'
                )
                self.publish_stat(
                    'input_timeout',
                    expected_move=(
                        self.sequence[self.index_of_expected]
                        if self.index_of_expected < len(self.sequence)
                        else None
                    ),
                    elapsed_s=round(self.input_elapsed_seconds, 4),
                    time_limit_s=self.input_time_limit_seconds,
                )
                self.input_start_time = None
                self.verify_player_sequence()
            return

        # Advance to the next move when the autonomous node acknowledges one.
        if not self.playing_sequence or not self.autonomous_ack:
            return

        if self.playback_index < len(self.sequence):
            # publish_next_move consumes the ack and increments playback_index.
            self.publish_next_move()
            return

        # The last published move has now been acknowledged.
        self.autonomous_ack = False
        self.playing_sequence = False
        self.waiting_for_input = True
        self.input_start_time = self.get_clock().now()
        self.input_elapsed_seconds = 0.0
        self.input_time_limit_seconds = (
            self.first_round_time
            + (len(self.sequence) - 1) * self.time_added_per_round
        )
        self.ready_publisher.publish(Bool(data=True))
        self.set_game_state(STATE_INPUT_WAIT)
        self.publish_stat(
            'input_window_open',
            time_limit_s=self.input_time_limit_seconds,
        )
        self.get_logger().info('Sequence playback complete. Ready for player input.')

    def publish_move_to_perform(self, move):
        command = AutonomousCommand()
        command.movetype = move
        command.movement_done = False
        self.command_publisher.publish(command)

    def get_step(self):
        return random.choices(self._weighted_move_ids, weights=self._move_weights, k=1)[0]

    def _resolve_settings_path(self) -> Path:
        """Trouve WebPHP/data/effective_game_settings.json quel que soit le chemin d'exécution (src/ ou install/)."""
        relative_target = Path("WebPHP") / "data" / "effective_game_settings.json"

        # 1. Remonte les dossiers parents à partir de l'emplacement du script pour trouver raspberryPI_Flash/WebPHP
        for parent in Path(__file__).resolve().parents:
            candidate = parent / relative_target
            if candidate.is_file():
                return candidate

        # 2. Secours : cherche sous le dossier personnel de l'utilisateur
        for candidate in Path.home().rglob("effective_game_settings.json"):
            if candidate.parent.name == "data" and candidate.parent.parent.name == "WebPHP":
                return candidate

        # 3. Chemin par défaut attendu
        return Path.home() / "5A" / "Memomove" / "raspberryPI_Flash" / relative_target


def main(args=None):
    rclpy.init(args=args)
    node = GameManagerNode()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()