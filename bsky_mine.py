"""Run the "Hourly Mines game.

Example usage:

  $ python bsky_mine.py bgsky.config.json
"""


import dataclasses
import enum
import random
import string
import sys
import time

import bgsky_202612
import minesweeper


@enum.unique
class Command(enum.IntEnum):
  DIG = 1
  FLAG = 2

  @staticmethod
  def parse(s: str) -> 'Command' | None:
    if not (len(s) == 3 or len(s) == 4):
      return None
    ls = s.lower()
    if ls == 'dig':
      return Command.DIG
    if ls == 'flag':
      return Command.FLAG
    return None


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
  command: Command
  position: Position

  def parse(s: str, num_rows: int, num_cols: int) -> 'Move' | None:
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


def main():
  creds = bgsky_202612.Credentials.from_jsonfile(sys.argv[1])

  game = minesweeper.MinesweeperGame(5, 5, 10)

  move_num = 1
  
  builder = bgsky_202612.PostBuilder(creds)
  builder.add_text('New Game!\n\n')
  builder.add_text(game.as_emoji())
  latest_post = builder.post()
  print(latest_post)

  while not game.has_won() and not game.has_died():
    time.sleep(3)
    print(game.recently_poked)
    replies = bgsky_202612.get_replies(latest_post.uri)
    valid_replies: list[tuple[Move, bgsky_202612.PostID]] = []
    for reply in replies:
      maybe_move = Move.parse(reply.post.text, 8, 8)
      if maybe_move is None:
        continue
      cell_val = game.board[(maybe_move.position.row, maybe_move.position.col)]
      if cell_val != minesweeper.CellValue.UNKNOWN:
        continue
      valid_replies.append((maybe_move, reply.post.id_))
    if not valid_replies:
      continue
    move, post = valid_replies[0]
    if move.command == Command.DIG:
      game.dig(move.position.row, move.position.col)
    elif move.command == Command.FLAG:
      game.plant_flag(move.position.row, move.position.col)

    builder = bgsky_202612.PostBuilder(creds)
    builder.add_text(f'Move No. {move_num}:\n\n')
    builder.add_text(f'  {move.command.name} at {move.position.letters}\n')
    if game.has_died():
      builder.add_text('\n  💥 KABOOM!! 💥\n 💥 GAME OVER  💥\n\n')
    elif game.has_won():
      tile = minesweeper.NUMERIC_EMOJI[game.board[move.position.tuple]]
      builder.add_text(f'   revealed: {tile}\n\n')
      builder.add_text('\n  😎 WE WON!! 😎\n\n')
    elif move.command is Command.DIG:
      tile = minesweeper.NUMERIC_EMOJI[game.board[move.position.tuple]]
      builder.add_text(f'   revealed: {tile}\n\n')
    builder.add_text(game.as_emoji())
    builder.quoting(post)    
    latest_post = builder.post()
    print(latest_post)
    move_num += 1


if __name__ == '__main__':
  main()