"""Library the SQLite database operations used to play Minesweeper on Bsky.

Also contains helpful container classes for parsing game moves.

TODO: consider making/requiring connection's row_factory a dictionary maker.
"""


import dataclasses
import datetime
import enum
import sqlite3
import string

import minesweeper


_LETTER_POSITIONS = {ch: i for i, ch in enumerate(string.ascii_lowercase)}


@enum.unique
class Command(enum.IntEnum):
  """The actions one can perform on the game board."""
  DIG = 1
  FLAG = 2

  @staticmethod
  def parse(s: str) -> Command | None:
    if not (len(s) == 3 or len(s) == 4):
      return None
    ls = s.lower()
    if ls == 'dig':
      return Command.DIG
    if ls == 'flag':
      return Command.FLAG
    return None



@dataclasses.dataclass(frozen=True)
class Position:
  row: int
  col: int

  @property
  def letters(self) -> str:
    return f'{string.ascii_uppercase[self.row]}, {self.col + 1}'

  @property
  def tuple(self) -> tuple[int, int]:
    return (self.row, self.col)

  @staticmethod
  def parse(s: str, num_rows: int, num_cols: int) -> Position | None:
    ss = s.strip()
    if len(ss) < 2:
      return None
    if len(ss) > 4:
      return None
    ls = ss.lower()
    ch1, ch2 = ls[0], ls[-1]
    if ch1 not in _LETTER_POSITIONS:
      return None
    row = _LETTER_POSITIONS[ch1]
    if row >= num_rows:
      return None
    col = int(ch2) - 1
    if col < 0 or col >= num_cols:
      return None
    return Position(row=row, col=col)


@dataclasses.dataclass(frozen=True)
class Move:
  command: Command
  position: Position

  def parse(s: str, num_rows: int, num_cols: int) -> Move | None:
    ss = s.split(maxsplit=1)
    if len(ss) != 2:
      return None
    cmd = Command.parse(ss[0])
    if cmd is None:
      return None
    pos = Position.parse(ss[1], num_rows=num_rows, num_cols=num_cols)
    if pos is None:
      return None
    return Move(cmd, pos)


_CREATE_GAME_TABLE = """
  CREATE TABLE IF NOT EXISTS games (
    game_id integer,
    created_sec integer,
    num_rows integer,
    num_cols integer,
    num_mines integer,
    seed text,
    won integer,
    died integer,

    CONSTRAINT uq_game_id UNIQUE (game_id),
    CONSTRAINT chk_num_rows CHECK (num_rows > 0),
    CONSTRAINT chk_num_cols CHECK (num_cols > 0),
    CONSTRAINT chk_bool_won CHECK (won = 0 OR won = 1),
    CONSTRAINT chk_bool_died CHECK (died = 0 OR died = 1)
  );
"""
_CREATE_MOVES_TABLE = """
  CREATE TABLE IF NOT EXISTS moves (
    game_id integer,
    move_id integer,
    time_sec integer,
    command text,
    row integer,
    col integer,
    user_did text,
    bot_post_uri text,
    bot_post_cid text,

    CONSTRAINT uq_game_move_id UNIQUE (game_id, move_id),
    CONSTRAINT chk_row CHECK (row >= 0),
    CONSTRAINT chk_col CHECK (col >= 0),
    CONSTRAINT chk_cmd CHECK (command = 'DIG' OR command = 'FLAG')
  );
"""


def initialize(conn: sqlite3.Connection):
  cur = conn.cursor()
  for creation_query in [_CREATE_GAME_TABLE, _CREATE_MOVES_TABLE]:
    cur.execute(creation_query)
  conn.commit()


# Select the latest game ID and details that hasn't ended yet.
_SELECT_LATEST_GAME = """
  SELECT game_id, num_rows, num_cols, num_mines, seed
  FROM games
  WHERE won == 0 AND died == 0
  ORDER BY game_id;
"""
# Select all moves associated with a given game ID.
_SELECT_MOVES = """
  SELECT
    command, row, col
  FROM moves
  WHERE game_id = :game_id
  ORDER BY move_id;
"""
# Select the largest game ID on record.
_SELECT_LARGEST_GAME_ID = """
  SELECT MAX(game_id) FROM games;
"""


@dataclasses.dataclass(frozen=True)
class StoredGame:
  game_id: int
  game: minesweeper.MinesweeperGame
  num_moves: int


def get_ongoing_game(conn: sqlite3.Connection) -> StoredGame | None:
  """Fetches an unfinished game at its latest state from the given database.
  
  If there are no unfinished games in the database, returns `None`.
  """
  cur = conn.cursor()
  cur.execute(_SELECT_LATEST_GAME)
  tup = cur.fetchone()
  if tup is None:
    return None
  game_id = tup[0]
  game = minesweeper.MinesweeperGame(tup[1], tup[2], tup[3], tup[4])
  cur.execute(_SELECT_MOVES, {'game_id': game_id})
  tup = cur.fetchone()
  num_moves = 0
  while tup != None:
    num_moves += 1
    cmd_str, row, col = tup
    cmd = Command.parse(cmd_str)
    if cmd is None:
      raise ValueError(f'Unsupported command string "{cmd_str}"')
    if cmd is Command.DIG:
      game.dig(row, col)
    elif cmd is Command.FLAG:
      game.plant_flag(row, col)
    tup = cur.fetchone()
  return StoredGame(game_id, game, num_moves)


def next_game_id(conn: sqlite3.Connection) -> int:
  cur = conn.cursor()
  cur.execute(_SELECT_LARGEST_GAME_ID)
  tup = cur.fetchone()
  if tup is None or tup[0] is None:
    return 0
  return int(tup[0]) + 1


_INSERT_GAME = """
  INSERT INTO games VALUES(
    :game_id,
    :created_sec,
    :num_rows,
    :num_cols,
    :num_mines,
    :seed,
    0,
    0
  )
"""

def new_game(
    conn: sqlite3.Connection,
    num_rows: int,
    num_cols: int,
    num_mines: int,
    seed: str
    ) -> int:
  """Creates a new record in the games table and returns its game ID."""
  id_ = next_game_id(conn)
  now = round(datetime.datetime.now().timestamp())
  cur = conn.cursor()
  cur.execute(
    _INSERT_GAME,
    {
      'game_id': id_,
      'created_sec': now,
      'num_rows': num_rows,
      'num_cols': num_cols,
      'num_mines': num_mines,
      'seed': seed,
    }
  )
  conn.commit()
  return id_



_INSERT_MOVE = """
  INSERT INTO moves VALUES(
    :game_id,
    :move_id,
    :time_sec,
    :command,
    :row,
    :col,
    :user_did,
    :bot_post_uri,
    :bot_post_cid
  )
"""


def store_move(
    conn: sqlite3.Connection,
    game_id: int,
    move_id: int,
    time: datetime.datetime,
    command: Command,
    row: int,
    col: int,
    user_did: int,
    post_uri: str,
    post_cid: str,
    ):
  cur = conn.cursor()
  cur.execute(
    _INSERT_MOVE,
    {
      'game_id': game_id,
      'move_id': move_id,
      'time_sec': round(time.timestamp()),
      'command': command.name,
      'row': row,
      'col': col,
      'user_did': user_did, 
      'bot_post_uri': post_uri,
      'bot_post_cid': post_cid
    }
    )
  conn.commit()


_END_GAME = """
  UPDATE games SET won = :won, died = :died
  WHERE game_id = :game_id;
"""


def _end_game(conn: sqlite3.Connection, game_id: int, died: bool):
  cur = conn.cursor()
  params = {
    'game_id': game_id,
    'won': 0 if died else 1,
    'died': 1 if died else 1,
  }
  cur.execute(_END_GAME, params)
  conn.commit()


def mark_won(conn: sqlite3.Connection, game_id: int):
  _end_game(conn, game_id, False)


def mark_dead(conn: sqlite3.Connection, game_id: int):
  _end_game(conn, game_id, True)