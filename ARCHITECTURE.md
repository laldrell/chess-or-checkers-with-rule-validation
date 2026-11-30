# Chess Project Architecture

## 1. Technologies

- Python
- Pygame 2.6.1
- JSON for save and load (planned)
- unittest for automated testing
- Minimax algorithm for AI
- Alpha-Beta Pruning for search optimization
- Git and GitHub for version control

## 2. Project Structure

| File | Responsibility | Status |
|------|----------------|--------|
| main.py | Application entry point | Planned |
| board.py | Chessboard structure | Planned |
| pieces.py | Chess piece definitions | Planned |
| rules.py | Move validation and chess rules | Planned |
| game.py | Game state and turn management | Implemented |
| ai.py | Computer opponent | Implemented |
| gui.py | Graphical user interface | Planned |
| storage.py | Save and load system | Planned |
| replay.py | Move replay system | Planned |
| test_game.py | Game logic tests | Implemented |
| test_ai.py | AI algorithm tests | Implemented |

## 3. Shared Standards

- Board: 8x8 nested list
- Empty squares: None
- Piece representation: wP, bK, wQ, etc.
- Player colors: "white" and "black"
- Board coordinates: (row, col)
- Move history coordinates: algebraic notation (e.g. "e2")
- White always plays first
- Game modes: "pvp" and "pvc"
- Difficulty levels: "easy", "medium", "hard"
- Code and comments must be in English

## 4. Game State

### Implemented Game Attributes

- mode
- current_turn
- game_over
- winner
- move_history
- status
- difficulty
- ai_depth

### Additional State Required for Integration

- Chessboard
- Castling rights
- En passant target
- Pawn promotion information

The additional state must be provided by the board and
rules modules during integration.

### Game Status Values

| Status | Description |
|--------|-------------|
| ongoing | Game is in progress |
| check | Current player's king is under attack |
| checkmate | Game ends with a winner |
| stalemate | Game ends in a draw |
| draw | Game ends in a draw |

## 5. Module Interfaces

### 5.1 Board Representation

- The board is an 8x8 nested list.
- Empty squares are represented by None.
- White pieces: wP, wR, wN, wB, wQ, wK.
- Black pieces: bP, bR, bN, bB, bQ, bK.
- Row 0 is rank 8.
- Row 7 is rank 1.
- Column 0 is file a.
- Column 7 is file h.

### 5.2 Move Representation

- A move contains a start and an end position.
- Board and rules modules use (row, col) tuples.
- Promotion moves also specify the promotion piece.
- Example: ((6, 4), (4, 4)) represents e2 to e4.

The Game module currently stores move history using
algebraic notation.

Example:

```python
{
    "player": "white",
    "start": "e2",
    "end": "e4"
}
```

Coordinate conversion is required during integration.

Promotion and other special move metadata must also
be supported by the final move history format.

### 5.3 Rules Interface (Planned)

- is_valid_move(state, move) -> bool
- get_legal_moves(state) -> list
- is_in_check(state, color) -> bool
- apply_move(state, move) -> new_state

The state must contain enough information to identify
the current player and all relevant chess rules.

The apply_move function used by AI must return an
independent simulated state without modifying the
original state.

### 5.4 Game Interface (Implemented)

Constructor:

```python
Game(mode="pvp", difficulty="medium")
```

Available methods:

- switch_turn()
- is_ai_turn() -> bool
- is_valid_position(position) -> bool
- record_move(start, end)
- get_move_history() -> list
- update_game_status(in_check, has_legal_moves)
- declare_draw()
- get_ai_move(state, get_legal_moves, apply_move, get_score)
- reset_game()

The Game class manages gameplay information but does
not independently validate chess piece movement rules.

The reset_game method resets gameplay information
while preserving the selected game mode and difficulty.

The board and special move rights must be reset
separately during integration.

### 5.5 AI Interface (Implemented)

Available functions:

- evaluate_board(board) -> int
- get_search_depth(difficulty) -> int
- minimax(state, depth, maximizing_player,
  get_legal_moves, apply_move, get_score,
  alpha, beta) -> number
- choose_move(state, depth, get_legal_moves,
  apply_move, get_score) -> move or None

Alpha and beta have default values of negative
and positive infinity, respectively.

The AI receives legal move generation, move simulation
and state evaluation functions as parameters.

This design allows the AI module to operate independently
of the board and rules implementations.

## 6. Artificial Intelligence Design

### 6.1 Piece Values

| Piece | Value |
|-------|-------|
| Pawn | 1 |
| Knight | 3 |
| Bishop | 3 |
| Rook | 5 |
| Queen | 9 |
| King | 0 |

The evaluation function calculates material advantage.

- Positive score: White advantage
- Negative score: Black advantage
- Zero score: Equal material

The king has a material value of zero because
checkmate must be evaluated separately.

Terminal state evaluation must be implemented
during integration.

### 6.2 Minimax Algorithm

- White is the maximizing player.
- Black is the minimizing player.
- The computer plays as black in PvC mode.
- Possible moves are explored recursively.
- The best move is selected according to the
  evaluation function.

### 6.3 Alpha-Beta Pruning

Alpha-Beta Pruning reduces unnecessary evaluations
in the Minimax search tree.

It improves search efficiency without changing
the optimal Minimax result.

### 6.4 Difficulty Levels

| Difficulty | Search Depth |
|------------|--------------|
| Easy | 1 |
| Medium | 2 |
| Hard | 3 |

The default difficulty is medium.

Search depths may be adjusted after performance
testing on the integrated chessboard.

## 7. Gameplay Workflow

1. Initialize the board and Game object.
2. Receive a move from the human player or AI.
3. Validate the move using the rules module.
4. Apply the legal move to the board state.
5. Record the move in the Game module.
6. Update the current player in the game and board state.
7. Check the new current player's king status.
8. Check whether the current player has legal moves.
9. Update the game status.
10. Continue until the game ends.

The game and board state must always agree on
which player's turn it is.

## 8. Integration Rules

- Legal moves must be generated by rules.py.
- AI must only select legal moves.
- AI simulations must not modify the real game state.
- Simulated moves must update the active player.
- Turn switching occurs only after a successful move.
- Move history is updated after each successful move.
- Move history is recorded before switching turns.
- The game state includes special move rights.
- Board coordinates must be converted when recording moves.
- No moves are recorded after the game ends.
- The GUI must display the current game status.
- The GUI must respect the selected game mode.
- AI must only play during black's turn in PvC mode.
- Checkmate and draw states must receive appropriate
  scores during AI evaluation.
- Board state and Game state must both be reset
  when starting a new game.

## 9. Team Responsibilities

### Miray

- Board structure
- Chess pieces
- Move validation
- Check, checkmate and stalemate detection
- Special chess rules
- Legal move generation

### Buse

- Game state management
- Turn management
- Move history
- Game modes
- Game status management
- AI opponent
- Board evaluation
- Minimax algorithm
- Alpha-Beta Pruning
- AI difficulty levels
- Game reset
- Game and AI unit testing

### Hilal

- Graphical user interface
- Main application
- Save and load system
- Replay system

## 10. Testing

The project uses Python's unittest framework.

Run all available tests:

```powershell
python -m unittest discover -v
```

### Current Test Results

| Module | Passed Tests |
|--------|--------------|
| Game Management | 29 |
| Artificial Intelligence | 13 |
| Total | 42 |

All 42 tests passed during the latest independent
Game and AI module testing.

### Tested Features

- Game initialization
- Turn switching
- Game modes
- Move history
- Coordinate validation
- Game status management
- Winner determination
- Draw management
- Game reset
- AI board evaluation
- Minimax algorithm
- Alpha-Beta Pruning
- AI move selection
- Difficulty levels
- Search depth validation

Full gameplay and integration tests are pending.

## 11. GitHub Workflow

- Each member works on their own feature branch.
- Each member commits from their own account.
- Features are tested before merging.
- Pull requests are reviewed by teammates.
- Approved changes are merged into the main branch.
- The main branch contains integrated code.

## 12. Current Development Status

The Game Management and Artificial Intelligence modules
have been implemented and independently tested.

Remaining work includes:

- Board and rules integration
- Coordinate conversion
- Special move metadata integration
- Terminal state evaluation for AI
- Graphical interface integration
- Save and load functionality
- Replay functionality
- End-to-end gameplay testing
- Final performance evaluation
