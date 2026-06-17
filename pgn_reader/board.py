"""Chess board representation with move generation and validation."""

from __future__ import annotations
from typing import List, Optional, Tuple
import copy


# Piece constants
EMPTY = '.'
PAWN = 'P'
KNIGHT = 'N'
BISHOP = 'B'
ROOK = 'R'
QUEEN = 'Q'
KING = 'K'

PIECE_MAP = {
    'P': ('♙', '♟'), 'N': ('♘', '♞'), 'B': ('♗', '♝'),
    'R': ('♖', '♜'), 'Q': ('♕', '♛'), 'K': ('♔', '♚'),
}

UNICODE_PIECES = {
    'P': '♙', 'N': '♘', 'B': '♗', 'R': '♖', 'Q': '♕', 'K': '♔',
    'p': '♟', 'n': '♞', 'b': '♝', 'r': '♜', 'q': '♛', 'k': '♚',
    '.': '·'
}

STARTING_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"


def _parse_fen_board(fen_board: str) -> List[List[str]]:
    """Parse the board portion of a FEN string into an 8x8 grid."""
    board = []
    for rank in fen_board.split('/'):
        row = []
        for ch in rank:
            if ch.isdigit():
                row.extend([EMPTY] * int(ch))
            else:
                row.append(ch)
        board.append(row)
    return board


def _board_to_fen_board(board: List[List[str]]) -> str:
    """Convert 8x8 grid back to FEN board string."""
    ranks = []
    for row in board:
        fen_rank = []
        empty = 0
        for sq in row:
            if sq == EMPTY:
                empty += 1
            else:
                if empty > 0:
                    fen_rank.append(str(empty))
                    empty = 0
                fen_rank.append(sq)
        if empty > 0:
            fen_rank.append(str(empty))
        ranks.append(''.join(fen_rank))
    return '/'.join(ranks)


def _square_to_coords(square: str) -> Tuple[int, int]:
    """Convert algebraic square like 'e4' to (row, col). 'a8' is (0,0)."""
    col = ord(square[0]) - ord('a')
    row = 8 - int(square[1])
    return row, col


def _coords_to_square(row: int, col: int) -> str:
    """Convert (row, col) to algebraic square. (0,0) is 'a8'."""
    return chr(ord('a') + col) + str(8 - row)


class Board:
    """Represents a chess board position.

    Supports:
    - Construction from FEN
    - SAN move parsing and application
    - Legal move generation
    - Check/checkmate/stalemate detection
    - Unicode board display
    """

    def __init__(self, fen: str = STARTING_FEN):
        parts = fen.split()
        self.grid = _parse_fen_board(parts[0])
        self.turn = parts[1] if len(parts) > 1 else 'w'
        self.castling = parts[2] if len(parts) > 2 else 'KQkq'
        self.en_passant = parts[3] if len(parts) > 3 else '-'
        self.halfmove = int(parts[4]) if len(parts) > 4 else 0
        self.fullmove = int(parts[5]) if len(parts) > 5 else 1

    def to_fen(self) -> str:
        """Export current position as FEN string."""
        board_str = _board_to_fen_board(self.grid)
        return f"{board_str} {self.turn} {self.castling} {self.en_passant} {self.halfmove} {self.fullmove}"

    def piece_at(self, square: str) -> str:
        """Get the piece at an algebraic square."""
        row, col = _square_to_coords(square)
        return self.grid[row][col]

    def _is_white(self, piece: str) -> bool:
        return piece.isupper()

    def _is_black(self, piece: str) -> bool:
        return piece.islower()

    def _is_own(self, piece: str) -> bool:
        if self.turn == 'w':
            return self._is_white(piece)
        return self._is_black(piece)

    def _is_enemy(self, piece: str) -> bool:
        if self.turn == 'w':
            return self._is_black(piece)
        return self._is_white(piece)

    def _find_king(self, color: str) -> Optional[Tuple[int, int]]:
        king = 'K' if color == 'w' else 'k'
        for r in range(8):
            for c in range(8):
                if self.grid[r][c] == king:
                    return (r, c)
        return None

    def _is_square_attacked(self, row: int, col: int, by_color: str) -> bool:
        """Check if a square is attacked by any piece of the given color."""
        # Check knight attacks
        knight = 'N' if by_color == 'w' else 'n'
        for dr, dc in [(-2,-1),(-2,1),(-1,-2),(-1,2),(1,-2),(1,2),(2,-1),(2,1)]:
            r, c = row + dr, col + dc
            if 0 <= r < 8 and 0 <= c < 8 and self.grid[r][c] == knight:
                return True

        # Check pawn attacks
        if by_color == 'w':
            for dc in [-1, 1]:
                r, c = row + 1, col + dc
                if 0 <= r < 8 and 0 <= c < 8 and self.grid[r][c] == 'P':
                    return True
        else:
            for dc in [-1, 1]:
                r, c = row - 1, col + dc
                if 0 <= r < 8 and 0 <= c < 8 and self.grid[r][c] == 'p':
                    return True

        # Check king attacks
        king = 'K' if by_color == 'w' else 'k'
        for dr in [-1, 0, 1]:
            for dc in [-1, 0, 1]:
                if dr == 0 and dc == 0:
                    continue
                r, c = row + dr, col + dc
                if 0 <= r < 8 and 0 <= c < 8 and self.grid[r][c] == king:
                    return True

        # Check sliding pieces (rook/queen along ranks/files, bishop/queen along diagonals)
        rook = 'R' if by_color == 'w' else 'r'
        queen = 'Q' if by_color == 'w' else 'q'
        bishop = 'B' if by_color == 'w' else 'b'

        for dr, dc in [(0,1),(0,-1),(1,0),(-1,0)]:
            r, c = row + dr, col + dc
            while 0 <= r < 8 and 0 <= c < 8:
                p = self.grid[r][c]
                if p != EMPTY:
                    if p == rook or p == queen:
                        return True
                    break
                r += dr
                c += dc

        for dr, dc in [(1,1),(1,-1),(-1,1),(-1,-1)]:
            r, c = row + dr, col + dc
            while 0 <= r < 8 and 0 <= c < 8:
                p = self.grid[r][c]
                if p != EMPTY:
                    if p == bishop or p == queen:
                        return True
                    break
                r += dr
                c += dc

        return False

    def is_in_check(self, color: Optional[str] = None) -> bool:
        """Is the given color (default: side to move) in check?"""
        color = color or self.turn
        king_pos = self._find_king(color)
        if king_pos is None:
            return False
        enemy = 'b' if color == 'w' else 'w'
        return self._is_square_attacked(king_pos[0], king_pos[1], enemy)

    def _generate_pseudo_legal_moves(self) -> List[Tuple[str, str, str]]:
        """Generate all pseudo-legal moves as (from_sq, to_sq, promotion)."""
        moves = []
        color = self.turn
        enemy_fn = self._is_enemy

        for r in range(8):
            for c in range(8):
                piece = self.grid[r][c]
                if piece == EMPTY or not self._is_own(piece):
                    continue

                from_sq = _coords_to_square(r, c)
                p_type = piece.upper()

                if p_type == 'P':
                    direction = -1 if color == 'w' else 1
                    start_row = 6 if color == 'w' else 1
                    promo_row = 0 if color == 'w' else 7

                    # Forward move
                    nr = r + direction
                    if 0 <= nr < 8 and self.grid[nr][c] == EMPTY:
                        if nr == promo_row:
                            for promo in ['q', 'r', 'b', 'n']:
                                moves.append((from_sq, _coords_to_square(nr, c), promo))
                        else:
                            moves.append((from_sq, _coords_to_square(nr, c), ''))
                        # Double push from starting position
                        if r == start_row:
                            nnr = r + 2 * direction
                            if self.grid[nnr][c] == EMPTY:
                                moves.append((from_sq, _coords_to_square(nnr, c), ''))

                    # Captures
                    for dc in [-1, 1]:
                        nc = c + dc
                        if 0 <= nc < 8 and 0 <= nr < 8:
                            target = self.grid[nr][nc]
                            target_sq = _coords_to_square(nr, nc)
                            if target != EMPTY and enemy_fn(target):
                                if nr == promo_row:
                                    for promo in ['q', 'r', 'b', 'n']:
                                        moves.append((from_sq, target_sq, promo))
                                else:
                                    moves.append((from_sq, target_sq, ''))
                            elif target_sq == self.en_passant:
                                moves.append((from_sq, target_sq, ''))

                elif p_type == 'N':
                    for dr, dc in [(-2,-1),(-2,1),(-1,-2),(-1,2),(1,-2),(1,2),(2,-1),(2,1)]:
                        nr, nc = r + dr, c + dc
                        if 0 <= nr < 8 and 0 <= nc < 8:
                            target = self.grid[nr][nc]
                            if target == EMPTY or enemy_fn(target):
                                moves.append((from_sq, _coords_to_square(nr, nc), ''))

                elif p_type == 'B':
                    for dr, dc in [(1,1),(1,-1),(-1,1),(-1,-1)]:
                        nr, nc = r + dr, c + dc
                        while 0 <= nr < 8 and 0 <= nc < 8:
                            target = self.grid[nr][nc]
                            if target == EMPTY:
                                moves.append((from_sq, _coords_to_square(nr, nc), ''))
                            elif enemy_fn(target):
                                moves.append((from_sq, _coords_to_square(nr, nc), ''))
                                break
                            else:
                                break
                            nr += dr
                            nc += dc

                elif p_type == 'R':
                    for dr, dc in [(0,1),(0,-1),(1,0),(-1,0)]:
                        nr, nc = r + dr, c + dc
                        while 0 <= nr < 8 and 0 <= nc < 8:
                            target = self.grid[nr][nc]
                            if target == EMPTY:
                                moves.append((from_sq, _coords_to_square(nr, nc), ''))
                            elif enemy_fn(target):
                                moves.append((from_sq, _coords_to_square(nr, nc), ''))
                                break
                            else:
                                break
                            nr += dr
                            nc += dc

                elif p_type == 'Q':
                    for dr, dc in [(0,1),(0,-1),(1,0),(-1,0),(1,1),(1,-1),(-1,1),(-1,-1)]:
                        nr, nc = r + dr, c + dc
                        while 0 <= nr < 8 and 0 <= nc < 8:
                            target = self.grid[nr][nc]
                            if target == EMPTY:
                                moves.append((from_sq, _coords_to_square(nr, nc), ''))
                            elif enemy_fn(target):
                                moves.append((from_sq, _coords_to_square(nr, nc), ''))
                                break
                            else:
                                break
                            nr += dr
                            nc += dc

                elif p_type == 'K':
                    for dr in [-1, 0, 1]:
                        for dc in [-1, 0, 1]:
                            if dr == 0 and dc == 0:
                                continue
                            nr, nc = r + dr, c + dc
                            if 0 <= nr < 8 and 0 <= nc < 8:
                                target = self.grid[nr][nc]
                                if target == EMPTY or enemy_fn(target):
                                    moves.append((from_sq, _coords_to_square(nr, nc), ''))

                    # Castling
                    enemy = 'b' if color == 'w' else 'w'
                    if color == 'w' and r == 7 and c == 4:
                        if 'K' in self.castling and self.grid[7][5] == EMPTY and self.grid[7][6] == EMPTY:
                            if not self._is_square_attacked(7, 4, enemy) and \
                               not self._is_square_attacked(7, 5, enemy) and \
                               not self._is_square_attacked(7, 6, enemy):
                                moves.append(('e1', 'g1', ''))
                        if 'Q' in self.castling and self.grid[7][3] == EMPTY and self.grid[7][2] == EMPTY and self.grid[7][1] == EMPTY:
                            if not self._is_square_attacked(7, 4, enemy) and \
                               not self._is_square_attacked(7, 3, enemy) and \
                               not self._is_square_attacked(7, 2, enemy):
                                moves.append(('e1', 'c1', ''))
                    elif color == 'b' and r == 0 and c == 4:
                        if 'k' in self.castling and self.grid[0][5] == EMPTY and self.grid[0][6] == EMPTY:
                            if not self._is_square_attacked(0, 4, enemy) and \
                               not self._is_square_attacked(0, 5, enemy) and \
                               not self._is_square_attacked(0, 6, enemy):
                                moves.append(('e8', 'g8', ''))
                        if 'q' in self.castling and self.grid[0][3] == EMPTY and self.grid[0][2] == EMPTY and self.grid[0][1] == EMPTY:
                            if not self._is_square_attacked(0, 4, enemy) and \
                               not self._is_square_attacked(0, 3, enemy) and \
                               not self._is_square_attacked(0, 2, enemy):
                                moves.append(('e8', 'c8', ''))

        return moves

    def _make_move(self, from_sq: str, to_sq: str, promotion: str = '') -> 'Board':
        """Make a move and return a new Board (does not check legality)."""
        new_board = copy.deepcopy(self)
        fr, fc = _square_to_coords(from_sq)
        tr, tc = _square_to_coords(to_sq)
        piece = new_board.grid[fr][fc]
        captured = new_board.grid[tr][tc]

        # En passant capture
        if piece.upper() == 'P' and to_sq == self.en_passant:
            ep_row = tr + (1 if self.turn == 'w' else -1)
            new_board.grid[ep_row][tc] = EMPTY

        # Move piece
        new_board.grid[tr][tc] = piece
        new_board.grid[fr][fc] = EMPTY

        # Promotion
        if promotion:
            promo_piece = promotion.upper() if self.turn == 'w' else promotion.lower()
            new_board.grid[tr][tc] = promo_piece

        # Castling rook movement
        if piece.upper() == 'K':
            if from_sq == 'e1' and to_sq == 'g1':
                new_board.grid[7][5] = 'R'
                new_board.grid[7][7] = EMPTY
            elif from_sq == 'e1' and to_sq == 'c1':
                new_board.grid[7][3] = 'R'
                new_board.grid[7][0] = EMPTY
            elif from_sq == 'e8' and to_sq == 'g8':
                new_board.grid[0][5] = 'r'
                new_board.grid[0][7] = EMPTY
            elif from_sq == 'e8' and to_sq == 'c8':
                new_board.grid[0][3] = 'r'
                new_board.grid[0][0] = EMPTY

        # Update en passant square
        if piece.upper() == 'P' and abs(fr - tr) == 2:
            ep_row = (fr + tr) // 2
            new_board.en_passant = _coords_to_square(ep_row, fc)
        else:
            new_board.en_passant = '-'

        # Update castling rights
        castling = list(new_board.castling)
        if from_sq == 'e1' or to_sq == 'e1':
            castling = [c for c in castling if c not in ('K', 'Q')]
        if from_sq == 'e8' or to_sq == 'e8':
            castling = [c for c in castling if c not in ('k', 'q')]
        if from_sq == 'a1' or to_sq == 'a1':
            castling = [c for c in castling if c != 'Q']
        if from_sq == 'h1' or to_sq == 'h1':
            castling = [c for c in castling if c != 'K']
        if from_sq == 'a8' or to_sq == 'a8':
            castling = [c for c in castling if c != 'q']
        if from_sq == 'h8' or to_sq == 'h8':
            castling = [c for c in castling if c != 'k']
        new_board.castling = ''.join(castling) or '-'

        # Update halfmove clock
        if piece.upper() == 'P' or captured != EMPTY:
            new_board.halfmove = 0
        else:
            new_board.halfmove += 1

        # Update fullmove number
        if self.turn == 'b':
            new_board.fullmove += 1

        # Switch turn
        new_board.turn = 'b' if self.turn == 'w' else 'w'

        return new_board

    def is_check(self) -> bool:
        """Is the side to move in check?"""
        return self.is_in_check(self.turn)

    def is_checkmate(self) -> bool:
        """Is the side to move in checkmate?"""
        return self.is_check() and len(self.legal_moves()) == 0

    def is_stalemate(self) -> bool:
        """Is the position stalemate?"""
        return not self.is_check() and len(self.legal_moves()) == 0

    def legal_moves(self) -> List[str]:
        """Generate all legal moves in SAN notation."""
        pseudo = self._generate_pseudo_legal_moves()
        legal = []
        for from_sq, to_sq, promo in pseudo:
            new_board = self._make_move(from_sq, to_sq, promo)
            # A move is legal if it doesn't leave own king in check
            if not new_board.is_in_check(self.turn):
                san = self._to_san(from_sq, to_sq, promo, new_board)
                legal.append(san)
        return legal

    def _to_san(self, from_sq: str, to_sq: str, promotion: str, result_board: 'Board') -> str:
        """Convert a move to SAN notation."""
        piece = self.grid[_square_to_coords(from_sq)[0]][_square_to_coords(from_sq)[1]]
        tr, tc = _square_to_coords(to_sq)
        target = self.grid[tr][tc]

        # Castling
        if piece.upper() == 'K' and from_sq == 'e1' and to_sq == 'g1':
            san = 'O-O'
        elif piece.upper() == 'K' and from_sq == 'e1' and to_sq == 'c1':
            san = 'O-O-O'
        elif piece.upper() == 'K' and from_sq == 'e8' and to_sq == 'g8':
            san = 'O-O'
        elif piece.upper() == 'K' and from_sq == 'e8' and to_sq == 'c8':
            san = 'O-O-O'
        elif piece.upper() == 'P':
            if from_sq[0] != to_sq[0]:
                san = from_sq[0] + 'x' + to_sq
            else:
                san = to_sq
            if promotion:
                san += '=' + promotion.upper()
        else:
            san = piece.upper()
            # Disambiguation
            fr, fc = _square_to_coords(from_sq)
            ambiguous = []
            for r in range(8):
                for c in range(8):
                    if (r, c) == (fr, fc):
                        continue
                    if self.grid[r][c].upper() == piece.upper() and self._is_own(self.grid[r][c]):
                        # Check if that piece can also reach to_sq
                        if _coords_to_square(r, c) in [fs for fs, ts, _ in self._generate_pseudo_legal_moves() if ts == to_sq]:
                            ambiguous.append((r, c))
            if ambiguous:
                if all(a[1] != fc for a in ambiguous):
                    san += from_sq[0]
                elif all(a[0] != fr for a in ambiguous):
                    san += from_sq[1]
                else:
                    san += from_sq
            if target != EMPTY or (piece.upper() == 'P' and to_sq == self.en_passant):
                san += 'x'
            san += to_sq

        # Check/checkmate
        if result_board.is_checkmate():
            san += '#'
        elif result_board.is_check():
            san += '+'

        return san

    def apply_san(self, san: str) -> 'Board':
        """Apply a SAN move and return the resulting board."""
        legal = self._generate_pseudo_legal_moves()
        for from_sq, to_sq, promo in legal:
            candidate = self._make_move(from_sq, to_sq, promo)
            candidate_san = self._to_san(from_sq, to_sq, promo, candidate)
            # Normalize SAN for comparison (strip check indicators)
            if candidate_san.rstrip('+#') == san.rstrip('+#'):
                return candidate
        raise ValueError(f"Illegal move: {san} in position {self.to_fen()}")

    def to_unicode(self) -> str:
        """Pretty-print the board using Unicode chess pieces."""
        lines = []
        lines.append("  a b c d e f g h")
        for r in range(8):
            rank_num = 8 - r
            row_pieces = []
            for c in range(8):
                row_pieces.append(UNICODE_PIECES.get(self.grid[r][c], self.grid[r][c]))
            lines.append(f"{rank_num} {' '.join(row_pieces)} {rank_num}")
        lines.append("  a b c d e f g h")
        return '\n'.join(lines)

    def __str__(self) -> str:
        return self.to_unicode()

    def __repr__(self) -> str:
        return f"Board('{self.to_fen()}')"
