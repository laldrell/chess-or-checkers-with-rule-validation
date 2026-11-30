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
- Legal move validation for all chess pieces
- Automatic check, checkmate and stalemate detection
- Castling
- En passant
- Pawn promotion
- Integration of board, rules, game and AI modules
- Full gameplay testing

## Project Structure

| File | Description |
|------|-------------|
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
game management and artificial intelligence functionality.

Run all available unit tests:

```powershell
python -m unittest discover -v
```

### Current Test Results

| Module | Passed Tests |
|--------|--------------|
| Game Management | 29 |
| Artificial Intelligence | 13 |
| Total | 42 |

All 42 unit tests passed during the latest Game and AI
module testing.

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

Full chess rule validation, graphical interface integration,
and end-to-end gameplay testing are pending.
