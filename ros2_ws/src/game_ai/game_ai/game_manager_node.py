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
import json  # [STATS]
import random

import rclpy
from rclpy.node import Node
from std_msgs.msg import Bool, Int32MultiArray, Int32, String  # [STATS]
from std_srvs.srv import Trigger
from interfaces.msg import AutonomousCommand, DetectedMotion

STATE_GAME_OFF = 0
STATE_SEQUENCE_PLAYING = 1
STATE_INPUT_WAIT = 2
STATE_GAME_SUCCESS = 3
STATE_GAME_FAILURE = 4

MAX_STEP_ID = 7

STEP_MAPPING = {"MARCHE_AVANT":1,
                "MARCHE_ARRIERE":2,
                "PAS_DROIT":3,
                "PAS_GAUCHE":4,
                "BRAS_GAUCHE_LEVE":5,
                "BRAS_DROIT_LEVE":6,
                "DEUX_BRAS_LEVES":7}

class GameManagerNode(Node):
    MAX_STEPS = 4
    INPUT_BASE_TIME_SECONDS = 5.0
    INPUT_EXTRA_TIME_PER_STEP_SECONDS = 2.0

    def __init__(self):
        super().__init__('game_manager_node')

        # attrib related to sequence

        self.sequence = []
        self.performed_sequence = []
        self.index_of_expected = 0
        self.playback_index = 0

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
        self.game_state = 0

        # other attrib

        self._pending_result_correct = False
        self._pending_result_input = []
        self.attempt_count = 0  # [STATS]
        

        # Publish current sequence: [1], [1, 4], [1, 4, 2], ...
        self.sequence_publisher = self.create_publisher(
            Int32MultiArray, '/game/sequence', 10
        )

        # Evaluate player answer.
        self.state_publisher = self.create_publisher(
            Int32, '/game/state', 10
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

        # [STATS] Publisher JSON pour memomove_processor
        self.stats_publisher = self.create_publisher(
            String,
            '/game/stats',
            10
        )

        self.state_timer = self.create_timer(0.1, self.publish_game_state)

        self.get_logger().info('Game manager ready. Call /game/start.')

    # [STATS] Helper pour publier un evenement statistique
    def publish_stat(self, event_type, extra_data=None):
        payload = {
            'timestamp_ns': self.get_clock().now().nanoseconds,
            'event': event_type,
            'game_state': self.game_state,
            'current_round': len(self.sequence),
            'max_rounds': self.MAX_STEPS,
            'expected_sequence': self.sequence.copy(),
            'attempt_in_round': self.attempt_count,
        }
        if extra_data:
            payload.update(extra_data)
        self.stats_publisher.publish(String(data=json.dumps(payload)))

    # Start or restart the game from the /game/start service.

    def service_start_game(self, request, response):
        
        self.start_game()
        response.success = True
        response.message = 'Game started. First sequence published.'
        return response

    # Start or restart the game after the start gesture is detected.

    def start_game(self):
        
        self.sequence = []
        self.game_running = True
        self.waiting_for_input = False
        self.attempt_count = 0  # [STATS]
        self.publish_stat('game_start')  # [STATS]
        self.run_game()

    # Append a random movement and play the complete sequence.

    def add_move(self):
        
        self.sequence.append(self.get_step())
        self.attempt_count = 0  # [STATS]

        message = Int32MultiArray()
        message.data = self.sequence.copy()
        self.sequence_publisher.publish(message)

        self.publish_stat('round_start')  # [STATS]
        self.get_logger().info(
            f'Round {len(self.sequence)} - sequence: {self.sequence}'
        )
        self.begin_playback()

    # start to pkay a new sequence

    def begin_playback(self):
        self.waiting_for_input = False #CHANGE
        self.playing_sequence = True
        self.performed_sequence = []
        self.playback_index = 0
        self.index_of_expected = 0
        self.ready_publisher.publish(Bool(data=False))

        self.set_game_state(STATE_SEQUENCE_PLAYING)

        # Publish Moves in Car command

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

    # receive ai prediction from jetson and act in function of which one we got

    def get_ai_prediction(self, message):
        
        if message.dynamic_event == 'SALUT_MAIN_DROITE' and not self.game_running:
            self.get_logger().info('Start gesture detected. Starting the game.')
            self.start_game()

        elif self.game_running and self.waiting_for_input:

            self.compare_expected_step_to_performed(message.dynamic_event)
            self.compare_expected_step_to_performed(message.walk)
            self.compare_expected_step_to_performed(message.posture)

            if len(self.performed_sequence) == len(self.sequence):
                self.input_start_time = None
                self.verify_player_sequence()

    # compare the expected step to the performed, if same, goto for the next comparison, 
    # we'll do the same for the next step for the next call, nothing else

    def compare_expected_step_to_performed(self, performed):
        if (self.index_of_expected < len(self.sequence) and performed in STEP_MAPPING and STEP_MAPPING[performed] == self.sequence[self.index_of_expected]):
            matched_step_id = self.sequence[self.index_of_expected]  # [STATS]
            self.performed_sequence.append(matched_step_id)
            self.index_of_expected += 1
            self.publish_stat('step_matched', {  # [STATS]
                'step_index': self.index_of_expected - 1,
                'move_id': matched_step_id,
                'move_name': performed,
                'elapsed_seconds': round(self.input_elapsed_seconds, 3),
            })
            self.get_logger().info('Good move, go to the next one')

    # check if player succeed to perform the whole step

    def check_success(self):

        if len(self.performed_sequence) == len(self.sequence):

            return True

        else:

            return False

    # called when deadline was reached or when player did enough steps.

    def verify_player_sequence(self):

        self.waiting_for_input = False
        correct = self.check_success()
        self.schedule_result_transition(correct, self.performed_sequence.copy())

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
        self.schedule_result_transition(correct, player_input)

    # Publish the result, then wait two seconds before continuing.

    def schedule_result_transition(self, correct, player_input):
        
        self._pending_result_correct = correct
        self._pending_result_input = player_input
        self.attempt_count += 1  # [STATS]
        if correct:
            self.set_game_state(STATE_GAME_SUCCESS)
        else:
            self.set_game_state(STATE_GAME_FAILURE)

        self.publish_stat('attempt_result', {  # [STATS]
            'correct': correct,
            'performed_sequence': player_input,
            'elapsed_seconds': round(self.input_elapsed_seconds, 3),
            'time_limit_seconds': self.input_time_limit_seconds,
            'timed_out': (not correct and self.input_elapsed_seconds >= self.input_time_limit_seconds),
        })

        self._result_pause_timer = self.create_timer(
            2.0, self.finish_result_pause
        )

    # Continue the game after the result has been shown for two seconds.

    def finish_result_pause(self):
        
        self._result_pause_timer.cancel()
        self._result_pause_timer = None

        if not self._pending_result_correct:
            self.get_logger().warn(
                f'Incorrect sequence: {self._pending_result_input}. '
                f'Expected {len(self.sequence)} moves. Replaying the sequence.'
            )
            self.begin_playback()
            return

        self.get_logger().info('Correct sequence!')

        if len(self.sequence) >= self.MAX_STEPS:
            self.game_running = False
            self.set_game_state(STATE_GAME_OFF)
            self.publish_stat('game_over', {'status': 'completed'})  # [STATS]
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

    # called every 50ms. Execute tasks that manager has to do according to the state in which he is. 
    # These tasks are Either :
    # check if deadine was reached in waiting for input state then check player sequence when deadline was reached or
    # goto the next step to show him to the player or
    # get ready for reading player moves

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
        self.publish_stat('input_ready', {  # [STATS]
            'time_limit_seconds': self.input_time_limit_seconds
        })
        self.get_logger().info('Sequence playback complete. Ready for player input.')
    

    # publish on the movement_to_perform topic the move to perform, would be received by Auto and Screen Node
    # move : move to publish

    def publish_move_to_perform(self, move):

        command = AutonomousCommand()
        command.movetype = move
        command.movement_done = False
        self.command_publisher.publish(command)

    # return a new step to append in self.sequence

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