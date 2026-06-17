"""Tests for pgn-reader."""

import os
import tempfile
import pytest
from pgn_reader import Game, PGNDatabase, Board


# --- Game parsing tests ---

SAMPLE_PGN = """
[Event "F/S Return Match"]
[Site "Belgrade, Serbia JUG"]
[Date "1992.11.04"]
[Round "29"]
[White "Fischer, Robert J."]
[Black "Spassky, Boris V."]
[Result "1/2-1/2"]

1. e4 e5 2. Nf3 Nc6 3. Bb5 a6 {This is the Morphy Defense} 4. Ba4 Nf6
5. O-O Be7 6. Re1 b5 7. Bb3 d6 8. c3 O-O 9. h3 Nb8 10. d4 Nbd7
1/2-1/2
"""


class TestGameParsing:
    def test_parse_headers(self):
        game = Game.from_pgn(SAMPLE_PGN)
        assert game.headers["White"] == "Fischer, Robert J."
        assert game.headers["Black"] == "Spassky, Boris V."
        assert game.headers["Event"] == "F/S Return Match"
        assert game.headers["Date"] == "1992.11.04"
        assert game.result == "1/2-1/2"

    def test_parse_moves(self):
        game = Game.from_pgn(SAMPLE_PGN)
        assert game.moves[0] == "e4"
        assert game.moves[1] == "e5"
        assert game.moves[2] == "Nf3"
        assert game.moves[3] == "Nc6"
        assert game.half_moves == 20

    def test_move_text(self):
        game = Game.from_pgn(SAMPLE_PGN)
        text = game.move_text()
        assert "1." in text
        assert "e4" in text
        assert "1/2-1/2" in text

    def test_white_black_properties(self):
        game = Game.from_pgn(SAMPLE_PGN)
        assert game.white == "Fischer, Robert J."
        assert game.black == "Spassky, Boris V."


class TestBoard:
    def test_starting_position(self):
        board = Board()
        fen = board.to_fen()
        assert fen == "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"

    def test_starting_legal_moves(self):
        board = Board()
        moves = board.legal_moves()
        assert len(moves) == 20  # 16 pawn moves + 4 knight moves
        assert "e4" in moves
        assert "Nf3" in moves

    def test_unicode_display(self):
        board = Board()
        display = board.to_unicode()
        assert "a b c d e f g h" in display
        assert "8" in display
        assert "1" in display

    def test_apply_move(self):
        board = Board()
        board2 = board.apply_san("e4")
        assert board2.turn == 'b'
        assert board2.piece_at("e4") == 'P'
        assert board2.piece_at("e2") == '.'

    def test_fen_roundtrip(self):
        board = Board()
        board = board.apply_san("e4")
        board = board.apply_san("e5")
        board = board.apply_san("Nf3")
        fen = board.to_fen()
        board2 = Board(fen)
        assert board2.to_fen() == fen

    def test_castling_kingside(self):
        # Set up a position where white can castle kingside
        board = Board("r3k2r/pppppppp/8/8/8/8/PPPPPPPP/R3K2R w KQkq - 0 1")
        moves = board.legal_moves()
        assert "O-O" in moves
        assert "O-O-O" in moves

    def test_check_detection(self):
        # Scholar's mate position
        board = Board("r1bqkb1r/pppp1Qpp/2n2n2/4p3/2B1P3/8/PPPP1PPP/RNB1K1NR b KQkq - 0 4")
        assert board.is_check()
        assert board.is_checkmate()

    def test_stalemate(self):
        # Ka8, Kb6, Qc7 — black has no legal moves and is not in check
        board = Board("k7/2Q5/1K6/8/8/8/8/8 b - - 0 1")
        assert board.is_stalemate()
        assert not board.is_check()


class TestGameBoardReplay:
    def test_fen_at_ply(self):
        game = Game.from_pgn(SAMPLE_PGN)
        # Starting position
        assert game.fen(at_move=0) == Board().to_fen()
        # After 1. e4
        assert "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq" in game.fen(at_move=1)

    def test_board_at_ply(self):
        game = Game.from_pgn(SAMPLE_PGN)
        b = game.board(at_move=0)
        assert isinstance(b, Board)
        assert b.turn == 'w'

    def test_final_fen(self):
        game = Game.from_pgn(SAMPLE_PGN)
        fen = game.fen()
        # Should be a valid FEN
        parts = fen.split()
        assert len(parts) == 6


class TestDatabase:
    def _write_temp_pgn(self, content):
        f = tempfile.NamedTemporaryFile(mode='w', suffix='.pgn', delete=False)
        f.write(content)
        f.close()
        return f.name

    def test_load_games(self):
        path = self._write_temp_pgn(SAMPLE_PGN + "\n" + SAMPLE_PGN)
        try:
            db = PGNDatabase(path)
            assert len(db) == 2
        finally:
            os.unlink(path)

    def test_search_by_player(self):
        path = self._write_temp_pgn(SAMPLE_PGN)
        try:
            db = PGNDatabase(path)
            results = db.search(player="Fischer")
            assert len(results) == 1
            results = db.search(player="Kasparov")
            assert len(results) == 0
        finally:
            os.unlink(path)

    def test_search_by_result(self):
        path = self._write_temp_pgn(SAMPLE_PGN)
        try:
            db = PGNDatabase(path)
            results = db.search(result="1/2-1/2")
            assert len(results) == 1
            results = db.search(result="1-0")
            assert len(results) == 0
        finally:
            os.unlink(path)

    def test_stats(self):
        path = self._write_temp_pgn(SAMPLE_PGN)
        try:
            db = PGNDatabase(path)
            s = db.stats()
            assert s['total_games'] == 1
            assert '1/2-1/2' in s['results']
        finally:
            os.unlink(path)

    def test_player_stats(self):
        path = self._write_temp_pgn(SAMPLE_PGN)
        try:
            db = PGNDatabase(path)
            ps = db.player_stats("Fischer")
            assert ps['games'] == 1
            assert ps['draws'] == 1
        finally:
            os.unlink(path)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
