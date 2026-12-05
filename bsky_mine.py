"""Run the "Hourly Mines game.

Example usage:

  $ python bsky_mine.py bgsky.config.json
"""


import dataclasses
import enum
import string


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


def _parse_pos_len2(ls: str, num_rows: int, num_cols: int) -> Position | None:
  ch1, ch2 = ls[0], ls[1]
  if ch1 not in _LETTER_POSITIONS or ch2 not in _LETTER_POSITIONS:
    return None
  row = _LETTER_POSITIONS[ch1]
  if row >= num_rows:
    return None
  col = _LETTER_POSITIONS[ch2] - num_rows
  if col < 0 or col >= num_cols:
    return None
  return Position(row=row, col=col)


def _parse_pos_comma(ls: str, num_rows: int, num_cols: int) -> Position | None:
  return _parse_pos_len2(ls[0] + ls[-1], num_rows, num_cols)


@dataclasses.dataclass(frozen=True)
class Position:
  row: int
  col: int

  @staticmethod
  def parse(s: str, num_rows: int, num_cols:int) -> 'Position' | None:
    if len(s) < 2:
      return None
    if len(s) > 4:
      return None
    ls = s.lower()
    if len(s) == 2:
      return _parse_pos_len2(ls, num_rows, num_cols)
    return _parse_pos_comma(ls, num_rows, num_cols)


def main():
  print(Position.parse('a,b', 4, 4))
  print(Position.parse('b,f', 4, 4))
  print(Position.parse('cf', 4, 4))
  print(Position.parse('d, f', 4, 4))


if __name__ == '__main__':
  main()