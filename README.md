# Chess with Rule Validation

SE307 – Programming with Python Term Project

A chess game developed using Python and Pygame, designed to
support legal move validation, human versus human gameplay,
and human versus computer gameplay using artificial intelligence.

## Team

- Betül Miray Kılıçaslan – [@miraykilicaslan](https://github.com/miraykilicaslan)
- Hilal Sena Demirel – [@laldrell](https://github.com/laldrell)
- Buse Güler – [@buse2791g](https://github.com/buse2791g)

## Technologies

- Python
- Pygame
- Git and GitHub
- Python unittest

## Implemented Features

### Chess Rules

Implemented in `board.py`, `pieces.py` and `rules.py`:

- 8x8 board and game state representation
- Legal move generation and validation for all pieces
  (moves that leave the own king in check are rejected)
- Castling on both sides, with all conditions (king and rook not moved,
  empty squares, king not in check and not passing through attacked squares)
- En passant
- Pawn promotion to queen, rook, bishop or knight
- Check, checkmate and stalemate detection
- Draw by insufficient material
- Draw by the 50-move rule (applied automatically after 100 half-moves
  without a capture or a pawn move)
- Threefold repetition detection (`is_threefold_repetition`), see
  Known Limitations

### Game Management

- Player versus Player (PvP) mode
- Player versus Computer (PvC) mode
- Turn management
- Move history tracking
- Chess coordinate validation
- Game status management
- Check, checkmate and stalemate status handling
- Draw management
- Winner determination
- Game reset functionality

### Artificial Intelligence

- Material-based board evaluation
- Minimax algorithm
- Alpha-Beta Pruning optimization
- AI move selection
- Search depth validation
- Three difficulty levels

| Difficulty | Search Depth |
|------------|--------------|
| Easy       | 1            |
| Medium     | 2            |
| Hard       | 3            |

### Planned Features and Integration

- Graphical 8x8 chessboard using Pygame
- Integration of board, rules, game and AI modules
- Full gameplay testing

## Project Structure

| File | Description |
|------|-------------|
| board.py | Board, coordinates and game state |
| pieces.py | Basic movement of every piece |
| rules.py | Chess rules, legal moves and game end detection |
| test_board.py | Board unit tests |
| test_pieces.py | Piece movement unit tests |
| test_rules.py | Chess rules unit tests |
| game.py | Game state and gameplay management |
| ai.py | Artificial intelligence and move selection |
| test_game.py | Game management unit tests |
| test_ai.py | Artificial intelligence unit tests |
| requirements.txt | Project dependencies |
| ARCHITECTURE.md | Project architecture and team workflow |
| README.md | Project documentation |
| .gitignore | Git exclusion configuration |

## Setup

```powershell
git clone https://github.com/laldrell/chess-or-checkers-with-rule-validation.git
cd chess-or-checkers-with-rule-validation
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Run

The graphical application will be available after module integration.

```powershell
python main.py
```

### Run Individual Modules

Game management demonstration:

```powershell
python game.py
```

AI board evaluation demonstration:

```powershell
python ai.py
```

## Testing

The project uses Python's unittest framework to verify
the chess rules, game management, artificial intelligence,
save/load and replay functionality.

Run all available unit tests:

```powershell
python -m unittest discover -v
```

### Current Test Results

| Module | Passed Tests |
|--------|--------------|
| Board (test_board.py) | 38 |
| Pieces (test_pieces.py) | 42 |
| Rules (test_rules.py) | 105 |
| Game Management (test_game.py) | 39 |
| Artificial Intelligence (test_ai.py) | 18 |
| Main (test_main.py) | 13 |
| Replay (test_replay.py) | 10 |
| Storage (test_storage.py) | 7 |
| Total | 272 |

All 272 unit tests passed on the integrated main branch.

The move generator was also checked against the standard "perft"
test positions used by chess programmers.

## Known Limitations

- Threefold repetition: `rules.is_threefold_repetition(states)` detects
  when the same position appears for the third time, but the game does
  not declare this draw automatically yet. A single game state does not
  store earlier positions, so the caller has to keep the list of states.
  Under FIDE rules this draw is claimed by a player, not automatic.
- The 50-move rule is applied automatically. Under FIDE rules it is a
  draw that a player claims (it becomes automatic after 75 moves).

## Development Workflow

- Each team member works on a separate feature branch.
- Changes are committed and pushed regularly.
- Unit tests are performed before integration.
- Pull requests are used for code review.
- Approved changes are merged into the main branch.

## Project Status

The project is currently under development.

The Game Management and Artificial Intelligence modules
have been implemented and unit tested.

The chess rule modules (board.py, pieces.py, rules.py) have
been implemented, unit tested and integrated with the Game,
AI and GUI modules.
