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

  def letters(self, num_rows: int) -> str:
    return (
      f'{string.ascii_lowercase[self.row]}, ' +
      f'{string.ascii_lowercase[num_rows + self.col]}'
    )

  @staticmethod
  def parse(s: str, num_rows: int, num_cols: int) -> Position | None:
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
  
  builder = bgsky_202612.PostBuilder(creds)
  builder.add_text('Testing the game grid labels:\n\n')
  builder.add_text(game.as_emoji())
  builder.post()


if __name__ == '__main__':
  main()