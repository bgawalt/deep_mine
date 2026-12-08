"""Run the "Hourly Mines game.

Example usage:

  $ python bsky_mine.py bgsky.config.json
"""


import dataclasses
import datetime
import random
import sqlite3
import string
import sys
import time

import bgsky_202612
import data_mine
import minesweeper


_LETTER_POSITIONS = {ch: i for i, ch in enumerate(string.ascii_lowercase)}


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
  command: minesweeper.Command
  position: Position

  def parse(s: str, num_rows: int, num_cols: int) -> Move | None:
    ss = s.split(maxsplit=1)
    if len(ss) != 2:
      return None
    cmd = minesweeper.Command.parse(ss[0])
    if cmd is None:
      return None
    pos = Position.parse(ss[1], num_rows=num_rows, num_cols=num_cols)
    if pos is None:
      return None
    return Move(cmd, pos)


def main():
  conn = sqlite3.Connection(sys.argv[1])
  data_mine.initialize(conn)

  game_state = data_mine.get_ongoing_game(conn)
  if game_state is None:
    print('none found, calling new_game')
    seed = input('Enter seed phrase: ')
    data_mine.new_game(
      conn, num_rows=5, num_cols=5, num_mines=5, seed=seed)
    conn.commit()
    game_state = data_mine.get_ongoing_game(conn)  

  print(f'Game #{game_state.game_id}')
  print('Num moves: ', game_state.num_moves)
  print(game_state.game.mine_positions)
  print(game_state.game.as_emoji())
  
  move_str = input('What move? ')
  move = Move.parse(
    move_str, game_state.game.num_rows, game_state.game.num_cols)
  if move is None:
    raise ValueError('Bad move: ' + move_str)
  
  row = move.position.row
  col = move.position.col
  if move.command == minesweeper.Command.DIG:
    print('Digging ', row, col)
    game_state.game.dig(row, col)
  else:
    print('Flagging ', row, col)
    game_state.game.plant_flag(row, col)
  data_mine.store_move(conn, game_state.game_id, game_state.num_moves, datetime.datetime.now(), move.command, row, col, 'test user', 'test uri', 'test cid')
  print('\n\n')
  print(game_state.game.as_emoji())
  if game_state.game.has_died():
    print('marking dead')
    data_mine.mark_dead(conn, game_state.game_id)
  elif game_state.game.has_won():
    print('marking won')
    data_mine.mark_won(conn, game_state.game_id)
  conn.commit()
  conn.close()


if __name__ == '__main__':
  main()