"""pgn-reader: A lightweight Python library for parsing chess PGN files."""

__version__ = "0.1.0"

from pgn_reader.game import Game
from pgn_reader.database import PGNDatabase
from pgn_reader.board import Board

__all__ = ["Game", "PGNDatabase", "Board"]
