"""PGN database — stream and search games from PGN files."""

from __future__ import annotations
import re
from typing import Iterator, List, Optional, Callable, Dict, Any
from collections import Counter
from pgn_reader.game import Game, parse_pgn_game


class PGNDatabase:
    """Stream and query games from a PGN file.

    Usage:
        db = PGNDatabase("games.pgn")
        for game in db:
            print(game.white, game.black)

        results = db.search(player="Kasparov", result="1-0")
    """

    def __init__(self, filepath: str):
        self.filepath = filepath
        self._games: Optional[List[Game]] = None

    def _load_all(self) -> List[Game]:
        if self._games is None:
            self._games = list(self._iter_games())
        return self._games

    def _iter_games(self) -> Iterator[Game]:
        """Stream games one at a time from the file."""
        with open(self.filepath, 'r', encoding='utf-8', errors='replace') as f:
            buffer = []
            in_game = False
            for line in f:
                stripped = line.strip()
                if stripped.startswith('[Event '):
                    if buffer and in_game:
                        game_text = '\n'.join(buffer)
                        try:
                            yield parse_pgn_game(game_text)
                        except Exception:
                            pass
                    buffer = [line]
                    in_game = True
                elif in_game:
                    buffer.append(line)

            # Last game
            if buffer and in_game:
                game_text = '\n'.join(buffer)
                try:
                    yield parse_pgn_game(game_text)
                except Exception:
                    pass

    def __iter__(self) -> Iterator[Game]:
        return self._iter_games()

    def __len__(self) -> int:
        return len(self._load_all())

    def __getitem__(self, index: int) -> Game:
        return self._load_all()[index]

    def search(
        self,
        player: Optional[str] = None,
        white: Optional[str] = None,
        black: Optional[str] = None,
        result: Optional[str] = None,
        eco: Optional[str] = None,
        min_moves: Optional[int] = None,
        max_moves: Optional[int] = None,
        event: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        predicate: Optional[Callable[[Game], bool]] = None,
    ) -> List[Game]:
        """Search games by criteria.

        Args:
            player: Partial match on White or Black (case-insensitive)
            white: Partial match on White player
            black: Partial match on Black player
            result: Exact match ("1-0", "0-1", "1/2-1/2", "*")
            eco: ECO code prefix match (e.g., "B90" or "B90-B99")
            min_moves: Minimum number of half-moves
            max_moves: Maximum number of half-moves
            event: Partial match on Event (case-insensitive)
            date_from: Date lower bound (e.g., "2020.01.01")
            date_to: Date upper bound
            predicate: Custom filter function(game) -> bool

        Returns:
            List of matching Game objects
        """
        results = []
        for game in self:
            if player:
                pl = player.lower()
                if pl not in game.white.lower() and pl not in game.black.lower():
                    continue
            if white:
                if white.lower() not in game.white.lower():
                    continue
            if black:
                if black.lower() not in game.black.lower():
                    continue
            if result and game.result != result:
                continue
            if eco:
                game_eco = game.eco
                if '-' in eco:
                    lo, hi = eco.split('-', 1)
                    if not (lo <= game_eco <= hi):
                        continue
                elif not game_eco.startswith(eco):
                    continue
            if min_moves is not None and game.half_moves < min_moves:
                continue
            if max_moves is not None and game.half_moves > max_moves:
                continue
            if event:
                if event.lower() not in game.event.lower():
                    continue
            if date_from and game.date < date_from:
                continue
            if date_to and game.date > date_to:
                continue
            if predicate and not predicate(game):
                continue
            results.append(game)
        return results

    def stats(self) -> Dict[str, Any]:
        """Compute statistics for the database."""
        games = self._load_all()
        results = Counter()
        openings = Counter()
        players = Counter()
        total_moves = 0

        for g in games:
            results[g.result] += 1
            if g.eco != '?':
                openings[g.eco] += 1
            players[g.white] += 1
            players[g.black] += 1
            total_moves += g.half_moves

        return {
            'total_games': len(games),
            'results': dict(results),
            'avg_moves': round(total_moves / len(games), 1) if games else 0,
            'top_openings': openings.most_common(10),
            'most_active_players': players.most_common(10),
        }

    def player_stats(self, name: str) -> Dict[str, Any]:
        """Get stats for a specific player."""
        wins = losses = draws = 0
        total = 0
        for g in self:
            is_white = name.lower() in g.white.lower()
            is_black = name.lower() in g.black.lower()
            if not is_white and not is_black:
                continue
            total += 1
            if g.result == '1-0':
                if is_white:
                    wins += 1
                else:
                    losses += 1
            elif g.result == '0-1':
                if is_black:
                    wins += 1
                else:
                    losses += 1
            else:
                draws += 1

        return {
            'player': name,
            'games': total,
            'wins': wins,
            'losses': losses,
            'draws': draws,
            'win_rate': round(wins / total, 3) if total else 0,
            'score_rate': round((wins + draws * 0.5) / total, 3) if total else 0,
        }
