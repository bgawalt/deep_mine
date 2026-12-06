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

  @staticmethod
  def parse(s: str, num_rows: int, num_cols:int) -> 'Position' | None:
    ss = s.strip()
    if len(ss) < 2:
      return None
    if len(ss) > 4:
      return None
    ls = ss.lower()
    ch1, ch2 = ls[0], ls[-1]
    if ch1 not in _LETTER_POSITIONS or ch2 not in _LETTER_POSITIONS:
      return None
    row = _LETTER_POSITIONS[ch1]
    if row >= num_rows:
      return None
    col = _LETTER_POSITIONS[ch2] - num_rows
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

  game = minesweeper.MinesweeperGame.beginner()

  all_positions = [(row, col) for row in range(8) for col in range(8)]
  random.shuffle(all_positions)
  move_num = 0

  
  builder = bgsky_202612.PostBuilder(creds)
  builder.add_text('New Game!\n\n')
  builder.add_text(game.as_emoji())
  builder.post()

  while not game.has_won() and not game.has_died():
    time.sleep(5)
    row, col = all_positions[move_num]
    if game.board[row, col] != minesweeper.CellValue.UNKNOWN:
      move_num += 1
      continue
    is_dig = random.random() < 0.8
    move_str = 'dig ' if is_dig else 'flag '
    move_str += f'{row}, {col}'

    builder = bgsky_202612.PostBuilder(creds)
    builder.add_text(f'Move #{move_num + 1}:\n\n')
    builder.add_text(move_str + '\n\n')

    if is_dig:
      game.dig(row, col)
    else:
      game.plant_flag(row, col)

    if game.has_died():
      builder.add_text('KABOOM!!!\n\n')
    elif game.has_won():
      builder.add_text('YOU WIN!!!\n\n')
    builder.add_text(game.as_emoji())
    builder.post()
    print(game.recently_poked[-1])

    move_num += 1


if __name__ == '__main__':
  main()