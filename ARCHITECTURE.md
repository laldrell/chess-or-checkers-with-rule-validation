# Chess Project Architecture

## 1. Technologies
- Python
- Pygame 2.6.1
- JSON for save and load
- unittest for testing
- Minimax algorithm for AI

## 2. Project Structure

- main.py: Application entry point
- board.py: Chessboard structure
- pieces.py: Chess piece definitions
- rules.py: Move validation and chess rules
- game.py: Game state and turn management
- ai.py: Computer opponent
- gui.py: Graphical user interface
- storage.py: Save and load system
- replay.py: Move replay system
- test_game.py: Game logic tests

## 3. Shared Standards

- Board: 8x8 nested list
- Empty squares: None
- Piece representation: wP, bK, wQ, etc.
- Player colors: "white" and "black"
- Coordinates: (row, col)
- White always plays first
- Game modes: "pvp" and "pvc"
- Code and comments must be in English

## 4. Game State

The game state must track:
- Current player
- Game mode
- Move history
- Castling rights
- En passant target
- Pawn promotion information
- Game status

## 5. Planned Functions

- is_valid_move()
- get_legal_moves()
- is_in_check()
- make_move()
- evaluate_board()

## 6. Team Responsibilities

### Miray
- Board structure
- Chess pieces
- Move validation
- Special chess rules

### Buse
- Game state management
- Turn management
- Move history
- Game modes
- AI opponent
- Game logic testing

### Hilal
- Graphical user interface
- Main application
- Save and load system
- Replay system

## 7. GitHub Workflow

- Each member works on their own branch.
- Each member commits from their own account.
- Features are tested before merging.
- Pull requests are reviewed by teammates.
- The main branch contains integrated code.
