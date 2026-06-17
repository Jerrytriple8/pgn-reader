"""CLI interface for pgn-reader."""

import argparse
import sys
import json
from pgn_reader import PGNDatabase, Game


def cmd_count(args):
    db = PGNDatabase(args.file)
    count = sum(1 for _ in db)
    print(f"{count} game(s) in {args.file}")


def cmd_head(args):
    db = PGNDatabase(args.file)
    for i, game in enumerate(db):
        if i >= args.n:
            break
        print(f"Game {i + 1}: {game.white} vs {game.black} [{game.result}]")
        print(f"  Event: {game.event}")
        print(f"  Date:  {game.date}")
        print(f"  ECO:   {game.eco}")
        print(f"  Moves: {game.half_moves} half-moves")
        print()


def cmd_search(args):
    db = PGNDatabase(args.file)
    kwargs = {}
    if args.player:
        kwargs['player'] = args.player
    if args.white:
        kwargs['white'] = args.white
    if args.black:
        kwargs['black'] = args.black
    if args.result:
        kwargs['result'] = args.result
    if args.eco:
        kwargs['eco'] = args.eco
    if args.min_moves:
        kwargs['min_moves'] = args.min_moves

    results = db.search(**kwargs)
    print(f"Found {len(results)} game(s):\n")
    for i, g in enumerate(results):
        print(f"  {i + 1}. {g.white} vs {g.black} — {g.result}")
        print(f"     {g.event}, {g.date} (ECO: {g.eco}, {g.half_moves} moves)")


def cmd_stats(args):
    db = PGNDatabase(args.file)
    s = db.stats()
    print(f"Total games: {s['total_games']}")
    print(f"Average moves: {s['avg_moves']}")
    print(f"\nResults:")
    for r, c in sorted(s['results'].items()):
        print(f"  {r}: {c}")
    print(f"\nTop openings:")
    for eco, c in s['top_openings']:
        print(f"  {eco}: {c} games")
    print(f"\nMost active players:")
    for name, c in s['most_active_players']:
        print(f"  {name}: {c} games")


def cmd_fen(args):
    db = PGNDatabase(args.file)
    games = list(db)
    if args.game < 1 or args.game > len(games):
        print(f"Game {args.game} not found (file has {len(games)} games)", file=sys.stderr)
        sys.exit(1)
    game = games[args.game - 1]
    if args.move is not None:
        print(game.fen(at_move=args.move))
    else:
        for i in range(game.half_moves + 1):
            print(f"Move {i}: {game.fen(at_move=i)}")


def cmd_board(args):
    db = PGNDatabase(args.file)
    games = list(db)
    if args.game < 1 or args.game > len(games):
        print(f"Game {args.game} not found", file=sys.stderr)
        sys.exit(1)
    game = games[args.game - 1]
    b = game.board(at_move=args.move)
    print(b)


def cmd_moves(args):
    db = PGNDatabase(args.file)
    games = list(db)
    if args.game < 1 or args.game > len(games):
        print(f"Game {args.game} not found", file=sys.stderr)
        sys.exit(1)
    game = games[args.game - 1]
    print(game.move_text())


def cmd_to_json(args):
    db = PGNDatabase(args.file)
    games_out = []
    for g in db:
        games_out.append({
            'white': g.white,
            'black': g.black,
            'result': g.result,
            'event': g.event,
            'date': g.date,
            'eco': g.eco,
            'moves': g.moves,
            'half_moves': g.half_moves,
            'headers': g.headers,
        })
    output = json.dumps(games_out, indent=2)
    if args.output:
        with open(args.output, 'w') as f:
            f.write(output)
        print(f"Wrote {len(games_out)} games to {args.output}")
    else:
        print(output)


def main():
    parser = argparse.ArgumentParser(
        prog='pgn-reader',
        description='Parse, search, and analyze chess PGN files'
    )
    sub = parser.add_subparsers(dest='command')

    # count
    p = sub.add_parser('count', help='Count games in a PGN file')
    p.add_argument('file')

    # head
    p = sub.add_parser('head', help='Show first N games')
    p.add_argument('file')
    p.add_argument('-n', type=int, default=5)

    # search
    p = sub.add_parser('search', help='Search games by criteria')
    p.add_argument('file')
    p.add_argument('--player', '-p')
    p.add_argument('--white', '-w')
    p.add_argument('--black', '-b')
    p.add_argument('--result', '-r')
    p.add_argument('--eco', '-e')
    p.add_argument('--min-moves', type=int)

    # stats
    p = sub.add_parser('stats', help='Show database statistics')
    p.add_argument('file')

    # fen
    p = sub.add_parser('fen', help='Show FEN positions')
    p.add_argument('file')
    p.add_argument('--game', '-g', type=int, default=1)
    p.add_argument('--move', '-m', type=int, default=None)

    # board
    p = sub.add_parser('board', help='Display board at a position')
    p.add_argument('file')
    p.add_argument('--game', '-g', type=int, default=1)
    p.add_argument('--move', '-m', type=int, default=None)

    # moves
    p = sub.add_parser('moves', help='Show move text')
    p.add_argument('file')
    p.add_argument('--game', '-g', type=int, default=1)

    # to-json
    p = sub.add_parser('to-json', help='Convert PGN to JSON')
    p.add_argument('file')
    p.add_argument('-o', '--output')

    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        sys.exit(1)

    commands = {
        'count': cmd_count, 'head': cmd_head, 'search': cmd_search,
        'stats': cmd_stats, 'fen': cmd_fen, 'board': cmd_board,
        'moves': cmd_moves, 'to-json': cmd_to_json,
    }
    commands[args.command](args)


if __name__ == '__main__':
    main()
