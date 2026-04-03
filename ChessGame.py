"""
Pawn Chess Game
===============
Game Rules:
1. White moves first.
2. Pawns can move forward one square to an empty location, or diagonally one square to capture
   an opponent's pawn at that location.
3. A player MUST capture an opponent's pawn if any capturing move is available.
4. After a capture, the capturing player immediately moves again with a different pawn that has
   not yet moved this turn.
5. The first player to advance a pawn to the opposite end of the board wins. If a player has no
   legal move on their turn, the other player wins immediately.
6. Black pawns start at row 1 and move toward row 7.
   White pawns start at row 6 and move toward row 0.
"""

import subprocess


BOARD_SIZE = 8
EMPTY_CELL = "__"
BLACK = "B"
WHITE = "W"
CAPTURED = None  # Sentinel value assigned to a pawn's position once it is eliminated


class PawnChessGame:
    """Manages the state and flow of a two-player Pawn Chess game."""

    def __init__(self):
        self.board = []
        self.black_pawn_positions = [CAPTURED] * BOARD_SIZE
        self.white_pawn_positions = [CAPTURED] * BOARD_SIZE
        self.black_moved_this_turn = [False] * BOARD_SIZE
        self.white_moved_this_turn = [False] * BOARD_SIZE
        self._initialize_board()

    # ------------------------------------------------------------------
    # Board setup
    # ------------------------------------------------------------------

    def _initialize_board(self):
        """Fill the 8×8 board and record each pawn's starting position."""
        self.board = [[EMPTY_CELL] * BOARD_SIZE for _ in range(BOARD_SIZE)]

        for col in range(BOARD_SIZE):
            self.board[1][col] = BLACK + str(col)
            self.board[6][col] = WHITE + str(col)
            self.black_pawn_positions[col] = [1, col]
            self.white_pawn_positions[col] = [6, col]

    # ------------------------------------------------------------------
    # Main game loop
    # ------------------------------------------------------------------

    def play(self):
        """
        Run the game loop, alternating turns between White (first) and Black
        until a win condition is reached.
        """
        is_black_turn = False  # White goes first

        while True:
            self.display_board()

            if not self._is_any_move_available(is_black_turn):
                # The player whose turn it is has no moves → the other player wins.
                winner = "White" if is_black_turn else "Black"
                print(f"Player {winner} wins the game!")
                break

            player_name = "Black" if is_black_turn else "White"
            print(f"Player {player_name}'s Turn")

            source_row, source_col, target_row, target_col = self._get_valid_move(is_black_turn)

            made_capture = self._apply_move(source_row, source_col, target_row, target_col, is_black_turn)

            if not made_capture:
                # No capture → end of turn: switch players and reset per-turn move tracking.
                is_black_turn = not is_black_turn
                self.white_moved_this_turn = [False] * BOARD_SIZE
                self.black_moved_this_turn = [False] * BOARD_SIZE

            if self._check_game_over():
                self.display_board()
                break

            subprocess.run(["clear"])

    # ------------------------------------------------------------------
    # Input handling
    # ------------------------------------------------------------------

    def _get_valid_move(self, is_black_turn):
        """
        Prompt the current player for move coordinates, repeating until a
        valid move is entered.

        Returns:
            Tuple (source_row, source_col, target_row, target_col) as ints.
        """
        while True:
            print("Enter coordinates: source_row source_col target_row target_col (space-separated)")
            raw = input().strip().split()

            if len(raw) != 4:
                print("Please enter exactly 4 integers.")
                continue

            try:
                source_row, source_col, target_row, target_col = map(int, raw)
            except ValueError:
                print("Invalid input — all values must be integers.")
                continue

            is_invalid, error_message = self._validate_move(
                source_row, source_col, target_row, target_col, is_black_turn
            )

            if is_invalid:
                print(error_message)
            else:
                return source_row, source_col, target_row, target_col

    # ------------------------------------------------------------------
    # Move validation
    # ------------------------------------------------------------------

    def _validate_move(self, source_row, source_col, target_row, target_col, is_black_turn):
        """
        Validate a proposed move against all game rules.

        Returns:
            Tuple (is_invalid: bool, error_message: str).
            A valid move returns (False, "").
        """
        # 1. Board boundary check
        coords = [source_row, source_col, target_row, target_col]
        if any(c < 0 or c >= BOARD_SIZE for c in coords):
            return True, "Coordinates must be within board boundaries (0–7)."

        # 2. Pawn must advance exactly one row in its forward direction
        if is_black_turn and source_row + 1 != target_row:
            return True, "Black must move its pawn forward (toward row 7)."
        if not is_black_turn and source_row - 1 != target_row:
            return True, "White must move its pawn forward (toward row 0)."

        # 3. There must be a friendly pawn at the source cell
        if self.board[source_row][source_col] == EMPTY_CELL:
            return True, "No pawn at the source position."

        source_cell = self.board[source_row][source_col]
        expected_color = BLACK if is_black_turn else WHITE
        if source_cell[0] != expected_color:
            return True, f"No {expected_color} pawn at the source position."

        # 4. The pawn must not have already moved this turn
        pawn_index = int(source_cell[1])
        already_moved = (
            self.black_moved_this_turn[pawn_index]
            if is_black_turn
            else self.white_moved_this_turn[pawn_index]
        )
        if already_moved:
            return True, "This pawn has already moved this turn."

        # 5. If any capture is available, the player must execute a capture
        if self._is_capture_available(is_black_turn):
            opponent_color = WHITE if is_black_turn else BLACK
            moving_diagonally = (target_col == source_col + 1 or target_col == source_col - 1)
            target_cell = self.board[target_row][target_col]
            target_has_opponent = target_cell != EMPTY_CELL and target_cell[0] == opponent_color

            if moving_diagonally and target_has_opponent:
                return False, ""
            return True, "A capture move is available and must be played."

        # 6. Normal forward move: target must be directly ahead and empty
        if target_col == source_col and self.board[target_row][target_col] == EMPTY_CELL:
            return False, ""

        return True, "Invalid move: the target square must be one step ahead and empty."

    # ------------------------------------------------------------------
    # Move execution
    # ------------------------------------------------------------------

    def _apply_move(self, source_row, source_col, target_row, target_col, is_black_turn):
        """
        Execute a validated move: update the board and pawn-position bookkeeping.

        Returns:
            True if the move resulted in a capture, False otherwise.
        """
        pawn_index = int(self.board[source_row][source_col][1])
        made_capture = False

        if is_black_turn:
            self.black_pawn_positions[pawn_index] = [target_row, target_col]
            self.black_moved_this_turn[pawn_index] = True

            if self.board[target_row][target_col] != EMPTY_CELL:
                captured_index = int(self.board[target_row][target_col][1])
                self.white_pawn_positions[captured_index] = CAPTURED
                made_capture = True
        else:
            self.white_pawn_positions[pawn_index] = [target_row, target_col]
            self.white_moved_this_turn[pawn_index] = True

            if self.board[target_row][target_col] != EMPTY_CELL:
                captured_index = int(self.board[target_row][target_col][1])
                self.black_pawn_positions[captured_index] = CAPTURED
                made_capture = True

        self.board[target_row][target_col] = self.board[source_row][source_col]
        self.board[source_row][source_col] = EMPTY_CELL

        return made_capture

    # ------------------------------------------------------------------
    # Game-state queries
    # ------------------------------------------------------------------

    def _is_capture_available(self, is_black_turn):
        """
        Determine whether the current player has at least one legal capture move.

        Skips pawns that have already moved this turn or have been captured.
        """
        if is_black_turn:
            pawns = self.black_pawn_positions
            moved = self.black_moved_this_turn
            forward = 1        # Black moves down the board
            opponent = WHITE
        else:
            pawns = self.white_pawn_positions
            moved = self.white_moved_this_turn
            forward = -1       # White moves up the board
            opponent = BLACK

        for i in range(BOARD_SIZE):
            if moved[i] or pawns[i] is CAPTURED:
                continue

            row, col = pawns[i]
            next_row = row + forward

            if next_row < 0 or next_row >= BOARD_SIZE:
                continue

            for next_col in (col - 1, col + 1):
                if 0 <= next_col < BOARD_SIZE:
                    target_cell = self.board[next_row][next_col]
                    if target_cell != EMPTY_CELL and target_cell[0] == opponent:
                        return True

        return False

    def _is_any_move_available(self, is_black_turn):
        """
        Check whether the current player has any legal move (capture or forward advance).

        Returns True if at least one move exists, False otherwise.
        """
        if self._is_capture_available(is_black_turn):
            return True

        if is_black_turn:
            pawns = self.black_pawn_positions
            moved = self.black_moved_this_turn
            forward = 1
        else:
            pawns = self.white_pawn_positions
            moved = self.white_moved_this_turn
            forward = -1

        for i in range(BOARD_SIZE):
            if moved[i] or pawns[i] is CAPTURED:
                continue

            row, col = pawns[i]
            next_row = row + forward

            if 0 <= next_row < BOARD_SIZE and self.board[next_row][col] == EMPTY_CELL:
                return True

        return False

    def _check_game_over(self):
        """
        Check if any pawn has reached the opposite end of the board.

        White wins by reaching row 0; Black wins by reaching row 7.
        Prints the winner and returns True if the game is over.
        """
        for col in range(BOARD_SIZE):
            if self.board[0][col] != EMPTY_CELL:
                print("Player White Wins!")
                return True
            if self.board[7][col] != EMPTY_CELL:
                print("Player Black Wins!")
                return True

        return False

    # ------------------------------------------------------------------
    # Display
    # ------------------------------------------------------------------

    def display_board(self):
        """Print the current board state to the console, one row per line."""
        for row in self.board:
            print("  ".join(row))
            print()


if __name__ == "__main__":
    game = PawnChessGame()
    game.play()
