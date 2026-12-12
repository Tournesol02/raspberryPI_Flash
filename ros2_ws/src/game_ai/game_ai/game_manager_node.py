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
import random

import rclpy
from rclpy.node import Node
from std_msgs.msg import Bool, Int32MultiArray, Int32
from std_srvs.srv import Trigger
from interfaces.msg import AutonomousCommand, DetectedMotion, GameStats

STATE_GAME_OFF = 0
STATE_SEQUENCE_PLAYING = 1
STATE_INPUT_WAIT = 2
STATE_GAME_SUCCESS = 3
STATE_GAME_FAILURE = 4

MAX_STEP_ID = 7

MOVE_MARCHE_AVANT = 1
MOVE_MARCHE_ARRIERE = 2

STEP_MAPPING = {
    "MARCHE_AVANT": 1,
    "MARCHE_ARRIERE": 2,
    "PAS_DROIT": 3,
    "PAS_GAUCHE": 4,
    "BRAS_GAUCHE_LEVE": 5,
    "BRAS_DROIT_LEVE": 6,
    "DEUX_BRAS_LEVES": 7,
}


class GameManagerNode(Node):
    MAX_STEPS = 4
    MAX_SEQUENCE_REPLAYS = 3         # Nombre max de rejeux de la séquence avant GAME OVER
    INPUT_BASE_TIME_SECONDS = 5.0
    INPUT_EXTRA_TIME_PER_STEP_SECONDS = 2.0

    # --- PARAMÈTRES DE SÉVÉRITÉ ---
    MIN_CONFIDENCE = 0.70            # Seuil minimal de confiance IA
    MOVE_VOTE_WINDOW = 5             # Fenêtre d'environ 0,5 s à 10 Hz
    REQUIRED_MOVE_VOTES = 3          # Tolère jusqu'à deux frames instables
    REQUIRE_PAIRED_WALK_MOVES = True # Reculer <=> avancer puis reculer, Avancer <=> reculer puis avancer

    def __init__(self):
        super().__init__('game_manager_node')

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

        # filtres de détection (sans retour au neutre obligatoire)
        self.candidate_move = None
        self.candidate_count = 0
        self.candidate_frames = []
        self.recent_moves = []           # Historique des derniers gestes confirmés
        self.last_confirmed_move = None  # Évite de valider deux fois le même geste sans geste intermédiaire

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
        self.sequence = []
        self.replay_count = 0
        self.game_running = True
        self.waiting_for_input = False
        self.playing_sequence = False
        self.input_start_time = None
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

        # Réinitialisation des filtres de détection
        self.candidate_move = None
        self.candidate_count = 0
        self.candidate_frames = []
        self.recent_moves = []
        self.last_confirmed_move = None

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

    def _is_pair_satisfied(self, move):
        """Vérifie les paires ordonnées pour avancer (1) et reculer (2)."""
        if not self.REQUIRE_PAIRED_WALK_MOVES:
            return True

        # Pour valider MARCHE_ARRIERE (2), il faut avoir vu MARCHE_AVANT (1) juste avant.
        if move == MOVE_MARCHE_ARRIERE:
            return len(self.recent_moves) >= 1 and self.recent_moves[-1] == MOVE_MARCHE_AVANT

        # Pour valider MARCHE_AVANT (1), il faut avoir vu MARCHE_ARRIERE (2) juste avant.
        if move == MOVE_MARCHE_AVANT:
            return len(self.recent_moves) >= 1 and self.recent_moves[-1] == MOVE_MARCHE_ARRIERE

        return True

    def _try_register_move_event(self, move):
        """Enregistre un geste/événement confirmé et vérifie s'il valide l'étape attendue."""
        self.recent_moves.append(move)
        self.recent_moves = self.recent_moves[-10:]

        # Exige qu'un autre geste/événement apparaisse avant de valider 2 fois le même mouvement.
        if move == self.last_confirmed_move:
            self.get_logger().info(
                f'Mouvement {move} identique au précédent : faites un autre geste avant de le répéter.'
            )
            return False

        self.last_confirmed_move = move
        return True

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
                f"dyn={message.dynamic_event} move={current_move if self.waiting_for_input else 'N/A'} "
                f"cnt={self.candidate_count} last={self.last_confirmed_move}"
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

        # Si un autre événement dynamique non mappé apparaît (ex: rotation), il peut servir
        # de geste intermédiaire pour débloquer une répétition du même mouvement.
        if current_move is None:
            if message.person_detected and message.dynamic_event:
                self.last_confirmed_move = f"dyn:{message.dynamic_event}"
            return

        # Vote temporel : quelques prédictions manquées ne coupent pas le geste.
        self.candidate_frames.append(current_move)
        self.candidate_frames = self.candidate_frames[-self.MOVE_VOTE_WINDOW:]
        self.candidate_move = current_move
        self.candidate_count = self.candidate_frames.count(current_move)

        # Valide le mouvement s'il apparaît dans la majorité des dernières frames.
        if self.candidate_count >= self.REQUIRED_MOVE_VOTES:
            confirmed = current_move
            self.candidate_move = None
            self.candidate_count = 0
            self.candidate_frames = []

            if self._try_register_move_event(confirmed):
                self.evaluate_confirmed_move(confirmed, float(message.confidence))

    def evaluate_confirmed_move(self, confirmed_move, confidence=None):
        expected_move = self.sequence[self.index_of_expected]
        elapsed_s = self._elapsed_input_s()

        if confirmed_move == expected_move and self._is_pair_satisfied(confirmed_move):
            self.played_moves.append(confirmed_move)
            self.performed_sequence.append(confirmed_move)
            self.index_of_expected += 1
            self.get_logger().info(
                f'Mouvement {confirmed_move} validé ({self.index_of_expected}/{len(self.sequence)})'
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
            reason = (
                'pair_not_satisfied'
                if confirmed_move == expected_move
                else 'wrong_move'
            )
            self.get_logger().warn(
                f'Mouvement non validé ({reason}) : {confirmed_move} '
                f'(attendu : {expected_move}, récents : {self.recent_moves})'
            )
            self.publish_stat(
                'move_wrong',
                expected_move=expected_move,
                detected_move=confirmed_move,
                confidence=confidence,
                reaction_time_s=elapsed_s,
                reason=reason,
            )

    # check if player succeed to perform the whole step
    def check_success(self):
        return (
            len(self.performed_sequence) == len(self.sequence)
            and self.played_moves == self.sequence
        )

    # called when deadline was reached or when player did enough steps.
    def verify_player_sequence(self):
        self.waiting_for_input = False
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

        if len(self.sequence) >= self.MAX_STEPS:
            self.game_running = False
            self.waiting_for_input = False
            self.playing_sequence = False
            self.input_start_time = None
            self.ready_publisher.publish(Bool(data=False))
            self.set_game_state(STATE_GAME_OFF)
            self.publish_stat('game_finished', completed_rounds=len(self.sequence))
            self.get_logger().info(f"Game finished: {self.MAX_STEPS} rounds completed!")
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
            self.INPUT_BASE_TIME_SECONDS
            + (len(self.sequence) - 1) * self.INPUT_EXTRA_TIME_PER_STEP_SECONDS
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
        return random.randint(1, MAX_STEP_ID)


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