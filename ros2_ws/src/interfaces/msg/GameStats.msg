# Event statistics published by game_manager_node on /game/stats.

# Game state values from game_manager_node.
int32 STATE_GAME_OFF=0
int32 STATE_SEQUENCE_PLAYING=1
int32 STATE_INPUT_WAIT=2
int32 STATE_GAME_SUCCESS=3
int32 STATE_GAME_FAILURE=4

# Timestamp in ROS clock seconds, retained as a scalar for easy data export.
float64 timestamp_ros_s
string event
bool game_running
int32 game_state
uint32 round
uint32 replay_count
uint32 max_replays
uint32 step_index
int32[] sequence
int32[] performed_sequence
int32[] played_moves

# Event-specific values. has_* flags distinguish an omitted value from zero.
bool has_new_move
int32 new_move
bool has_correct
bool correct
bool has_expected_move
int32 expected_move
bool has_detected_move
int32 detected_move
bool has_confidence
float32 confidence
bool has_reaction_time
float32 reaction_time_s
bool has_elapsed
float32 elapsed_s
bool has_time_limit
float32 time_limit_s
bool has_completed_rounds
uint32 completed_rounds

# Empty arrays and strings mean that the event did not provide these values.
int32[] expected_sequence
int32[] player_input
int32[] last_input
string source
string reason
