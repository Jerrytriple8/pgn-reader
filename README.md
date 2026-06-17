# pgn-reader ♟️

A lightweight Python library and CLI tool for parsing, analyzing, and querying chess [PGN (Portable Game Notation)](https://en.wikipedia.org/wiki/Portable_Game_Notation) files.

No external dependencies. Pure Python. Fast.

## Features

- **Parse PGN files** — handles multi-game files, nested comments, NAGs, variations
- **Board reconstruction** — replay games to any position, get FEN at any ply
- **Search & filter** — find games by player, ECO code, result, date range, or material pattern
- **Statistics** — player win rates, opening popularity, game length distributions
- **CLI tool** — query your PGN collection from the terminal
- **Streaming** — process huge files without loading everything into memory

## Installation

```bash
pip install pgn-reader
```

Or from source:

```bash
git clone https://github.com/Jerrytriple8/pgn-reader.git
cd pgn-reader
pip install -e .
```

## Quick Start

### Python API

```python
from pgn_reader import PGNDatabase, Game

# Parse a file (streaming — memory efficient)
db = PGNDatabase("games.pgn")
print(f"Found {len(db)} games")

for game in db:
    print(f"{game.headers['White']} vs {game.headers['Black']} — {game.result}")
    print(f"  Event: {game.headers.get('Event', '?')}")
    print(f"  Moves: {game.half_moves} half-moves")
    print(f"  Final FEN: {game.fen()}")
```

### Parse a single game string

```python
from pgn_reader import Game

pgn = """
[Event "Casual Game"]
[White "Kasparov, Garry"]
[Black "Karpov, Anatoly"]
[Result "1-0"]

1. e4 e5 2. Nf3 Nc6 3. Bb5 a6 4. Ba4 Nf6 5. O-O Be7 1-0
"""

game = Game.from_pgn(pgn)
print(game.headers["White"])      # "Kasparov, Garry"
print(game.moves)                  # ['e4', 'e5', 'Nf3', ...]
print(game.fen())                  # final position FEN
print(game.fen(at_move=3))        # FEN after 3rd move pair
print(game.comments)               # {move_index: comment_text}
```

### Board at any position

```python
board = game.board(at_move=4)
print(board)
# ♜ ♞ ♝ ♛ ♚ ♝ ♞ ♜
# ♟ ♟ ♟ . . ♟ ♟ ♟
# . . . . ♟ . . .
# . ♗ . . . . . .
# . . . . ♙ . . .
# . . . . . ♘ . .
# ♙ ♙ ♙ ♙ . ♙ ♙ ♙
# ♖ ♘ ♗ ♕ ♔ . . ♖

print(board.to_fen())
# "r1bqkb1r/1ppp1ppp/p1n2n2/1B2p3/4P3/5N2/PPPP1PPP/RNBQ1RK1 b kq - 1 5"

# Legal moves from current position
print(board.legal_moves())
```

### Search & Filter

```python
from pgn_reader import PGNDatabase

db = PGNDatabase("mega_file.pgn")

# Find all games by a player (case-insensitive partial match)
kasparov_games = db.search(player="Kasparov")

# Filter by multiple criteria
interesting = db.search(
    player="Carlsen",
    result="1-0",
    min_moves=40,
    eco="C42"       # Petrov Defense
)

for g in interesting:
    print(f"{g.headers['Date']} — {g.headers['White']} vs {g.headers['Black']}")
```

### Statistics

```python
stats = db.stats()
print(stats)
# {
#   'total_games': 15420,
#   'results': {'1-0': 5230, '0-1': 4890, '1/2-1/2': 5300},
#   'avg_moves': 38.7,
#   'top_openings': [('B90', 412), ('C42', 389), ...],
#   'most_active_players': [('Kasparov', 230), ...]
# }

# Per-player stats
p_stats = db.player_stats("Carlsen")
print(p_stats)
# {'wins': 120, 'losses': 34, 'draws': 89, 'win_rate': 0.494, ...}
```

## CLI Usage

```bash
# Count games in a file
pgn-reader count games.pgn

# Show summary of first 10 games
pgn-reader head games.pgn -n 10

# Search games by player
pgn-reader search games.pgn --player "Fischer" --result "1-0"

# Get stats for a PGN file
pgn-reader stats games.pgn

# Export specific game to FEN list
pgn-reader fen games.pgn --game 3

# Show a board position
pgn-reader board games.pgn --game 1 --move 20

# Convert PGN to JSON
pgn-reader to-json games.pgn -o games.json

# Filter games by ECO code
pgn-reader search games.pgn --eco "B90-B99"
```

## PGN Format

This parser handles the full PGN specification including:

- Seven Tag Roster (Event, Site, Date, Round, White, Black, Result)
- Optional tags (ECO, WhiteElo, BlackElo, Annotator, etc.)
- Standard Algebraic Notation (SAN) moves
- Move numbers and variations `1. e4 (1. d4 d5) e5`
- Comments `{This is a critical move}`
- NAGs `$1 $2 $3` (Numeric Annotation Glyphs)
- Recursive variations `1. e4 e5 (1... c5 2. Nf3) 2. Nf3`

## Requirements

- Python 3.8+
- No external dependencies

## License

MIT

## Contributing

Pull requests welcome! Please include tests for any new features.
