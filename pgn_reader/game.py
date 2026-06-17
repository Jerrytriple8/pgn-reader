"""PGN game parser — parses a single PGN game string into a Game object."""

from __future__ import annotations
import re
from typing import Dict, List, Optional
from pgn_reader.board import Board, STARTING_FEN


class Game:
    """Represents a parsed chess game.

    Attributes:
        headers: Dict of PGN tags (Event, Site, Date, White, Black, Result, etc.)
        moves: List of moves in SAN notation
        comments: Dict mapping move index to comment text
        result: Game result string ("1-0", "0-1", "1/2-1/2", or "*")
    """

    __slots__ = ('headers', 'moves', 'comments', 'result', '_move_boards')

    def __init__(self):
        self.headers: Dict[str, str] = {}
        self.moves: List[str] = []
        self.comments: Dict[int, str] = {}
        self.result: str = '*'
        self._move_boards: Optional[List[Board]] = None

    @staticmethod
    def from_pgn(pgn_text: str) -> 'Game':
        """Parse a single PGN game from a string."""
        return parse_pgn_game(pgn_text)

    @property
    def half_moves(self) -> int:
        """Number of half-moves (plies) in the game."""
        return len(self.moves)

    @property
    def white(self) -> str:
        return self.headers.get('White', '?')

    @property
    def black(self) -> str:
        return self.headers.get('Black', '?')

    @property
    def event(self) -> str:
        return self.headers.get('Event', '?')

    @property
    def date(self) -> str:
        return self.headers.get('Date', '????.??.??')

    @property
    def eco(self) -> str:
        return self.headers.get('ECO', '?')

    def _build_boards(self) -> List[Board]:
        """Lazily build the list of board positions."""
        if self._move_boards is not None:
            return self._move_boards

        boards = [Board(STARTING_FEN)]
        board = boards[0]
        for san in self.moves:
            try:
                board = board.apply_san(san)
                boards.append(board)
            except ValueError:
                # If a move can't be parsed, append the last known board
                boards.append(board)
        self._move_boards = boards
        return boards

    def fen(self, at_move: Optional[int] = None) -> str:
        """Get FEN at a given ply (0 = starting position). None = final."""
        boards = self._build_boards()
        if at_move is None:
            return boards[-1].to_fen()
        at_move = max(0, min(at_move, len(boards) - 1))
        return boards[at_move].to_fen()

    def board(self, at_move: Optional[int] = None) -> Board:
        """Get Board object at a given ply."""
        boards = self._build_boards()
        if at_move is None:
            return boards[-1]
        at_move = max(0, min(at_move, len(boards) - 1))
        return boards[at_move]

    def move_text(self) -> str:
        """Reconstruct the move text with move numbers."""
        parts = []
        for i, san in enumerate(self.moves):
            if i % 2 == 0:
                move_num = i // 2 + 1
                parts.append(f"{move_num}.")
            parts.append(san)
        parts.append(self.result)
        return ' '.join(parts)

    def __repr__(self) -> str:
        return f"Game({self.white} vs {self.black}, {self.date}, {self.result})"


def parse_pgn_game(text: str) -> Game:
    """Parse a PGN game string into a Game object.

    Handles:
    - Tag pairs [Key "Value"]
    - Move text with SAN notation
    - Comments {text}
    - Variations (recursive) — stripped for mainline
    - NAGs like $1, $2
    - Result at end
    """
    game = Game()
    text = text.strip()

    # Extract headers
    header_pattern = re.compile(r'\[(\w+)\s+"([^"]*)"\]')
    for match in header_pattern.finditer(text):
        game.headers[match.group(1)] = match.group(2)

    # Extract move text (everything after headers)
    # Find end of headers
    last_header_end = 0
    for match in header_pattern.finditer(text):
        last_header_end = match.end()

    move_text = text[last_header_end:].strip()

    # Remove comments
    comments = {}
    comment_idx = 0

    def replace_comment(m):
        nonlocal comment_idx
        # Track which move this comment is near
        comments[comment_idx] = m.group(1).strip()
        comment_idx += 1
        return ''

    # Remove nested comments and variations
    # First pass: remove comments
    clean = re.sub(r'\{([^}]*)\}', replace_comment, move_text)

    # Remove variations (parenthesized) — handle nesting
    while '(' in clean:
        clean = re.sub(r'\([^()]*\)', '', clean)

    # Remove NAGs
    clean = re.sub(r'\$\d+', '', clean)

    # Remove move numbers (with optional dots)
    clean = re.sub(r'\d+\.{1,3}\s*', ' ', clean)

    # Remove result
    result_match = re.search(r'(1-0|0-1|1/2-1/2|\*)\s*$', clean)
    if result_match:
        game.result = result_match.group(1)
        clean = clean[:result_match.start()]

    # Split remaining into tokens
    tokens = clean.split()
    game.moves = [t for t in tokens if t and not t.startswith('{')]

    # Store the result
    if 'Result' in game.headers:
        game.result = game.headers['Result']

    # Map comments to approximate move indices (simplified)
    game.comments = comments

    return game
