"""Library defining Minesweeper game, with main() letting you play it.

To play a game, optionally add 'm' or 'h' to your command line arguments:

$ python minesweeper.py {m | h}

That will let you play a _m_edium or _h_ard board (and will otherwise have you
play an easy board).
"""

import enum
import sys
import random


@enum.unique
class Command(enum.IntEnum):
  """The actions one can perform on the game board."""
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


@enum.unique
class CellValue(enum.Enum):
  """Non-numeric values that can be held by a game cell."""
  UNKNOWN = (".", "🟩", -1)
  FLAG = ("F", "🚩", -2)
  OUT_OF_BOUNDS = ("x", "x", -3)
  MINE = ("#", "💣", -4)
  BLOWN_MINE = ("*", "💥", -5)
  LAVA = ("~", "🔥", -6)

  def __int__(self):
    return self.value[2]


NUMERIC_EMOJI = tuple(["🟫", "1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣"])


def _display_cell(cell_value: CellValue | int, use_emoji: bool = False):
  """Single character to display for the given cell_value."""
  if isinstance(cell_value, CellValue):
    return cell_value.value[1 if use_emoji else 0]
  if use_emoji:
    return NUMERIC_EMOJI[cell_value]
  return ' ' if cell_value == 0 else str(cell_value)


class MinesweeperGame(object):

  def __init__(self, num_rows: int, num_cols: int, num_mines: int, seed=None):
    if num_rows < 1:
      raise ValueError("num_rows must be positive")
    if num_cols < 1:
      raise ValueError("num_cols must be positive")
    if num_mines < 0:
      raise ValueError("num_mines must be non-negative")
    if num_mines > (num_rows * num_cols):
      raise ValueError(
        f"num_mines ({num_mines}) can't exceed than the total number of "
        f'grid points ({num_rows * num_cols})')
    self.num_rows = num_rows
    self.num_cols = num_cols
    self.dead = False
    # Choose random mine positions
    # TODO: Use a `random.Random` generator instead.
    random.seed(seed)
    self.mine_positions = set(
      random.sample(
          [(row, col) for row in range(num_rows) for col in range(num_cols)],
          num_mines
        )
      )
    if len(self.mine_positions) != num_mines:
      raise ValueError(f'len {len(self.mine_positions)} param {num_mines}')
    # Precompute number of neighboring mines for each square
    # Start by every square thinking it has zero neighbors:
    self.num_neighbors = {
        (row, col): 0 for row in range(num_rows) for col in range(num_cols)
      }
    # Then, for every mine, increment its neighbors' counts:
    for mine_position in self.mine_positions:
      mrow, mcol = mine_position
      for drow in (mrow - 1, mrow, mrow + 1):
        for dcol in (mcol - 1, mcol, mcol + 1):
          if self.valid_position(drow, dcol):
            self.num_neighbors[(drow, dcol)] += 1
    self.board = {
        (row, col): CellValue.UNKNOWN
        for row in range(num_rows)
        for col in range(num_cols)
      }
    self.dug_count = 0
    self.flag_count = 0
    # Keep track of cells dug up or flagged since the last visualization:
    self.recently_poked = []

  @staticmethod
  def beginner(seed=None) -> MinesweeperGame:
    """Start a new game with 10 mines on an 8x8 board."""
    return MinesweeperGame(8, 8, 10, seed)

  @staticmethod
  def intermediate(seed=None) -> MinesweeperGame:
    """Start a new game with 40 mines on a 16x16 board."""
    return MinesweeperGame(16, 16, 40, seed)

  @staticmethod
  def expert(seed=None) -> MinesweeperGame:
    """Start a new game with 99 mines on a 24x24 board."""
    return MinesweeperGame(24, 24, 99, seed)

  def valid_position(self, row: int, col: int) -> bool:
    """Is the (row, col) gridpoint a valid part of this game grid?"""
    return 0 <= row < self.num_rows and 0 <= col < self.num_cols

  def plant_flag(self, row: int, col: int) -> None:
    """Update this board by putting a flag at (row, col)."""
    if not self.valid_position(row, col):
      raise ValueError("Can't plant a flag outside the board")
    self.recently_poked.append((row, col))
    self.board[(row, col)] = CellValue.FLAG
    self.flag_count += 1

  def dig(self, row: int, col: int) -> None:
    """Returns True iff you dig a *new* hole and survive."""
    if self.dead:
      raise ValueError("What's dead can never dig")
    self.recently_poked.append((row, col))
    if not self.valid_position(row, col):
      # sure.  just dig wherever.  no mines outside the board anyway.
      return True
    if (row, col) in self.mine_positions:
      for mtuple in self.mine_positions:
        self.board[mtuple] = CellValue.MINE
      self.board[(row, col)] = CellValue.BLOWN_MINE
      self.dead = True
      return False
    if self.board[(row, col)] != CellValue.UNKNOWN:
      self.board[(row, col)] = CellValue.LAVA
      self.dead = True
      return False
    neighbors = self.num_neighbors[(row, col)]
    self.board[(row, col)] = neighbors
    # If no neighboring cells are mines, dig up all those cells, too:
    if neighbors == 0:
      # Explore all neighbors
      seen = set()
      to_dig = []
      for drow in (row - 1, row, row + 1):
        for dcol in (col - 1, col, col + 1):
          if not self.valid_position(drow, dcol):
            continue
          if self.board[(drow, dcol)] == CellValue.UNKNOWN:
            to_dig.append((drow, dcol))
      while len(to_dig) > 0:
        nrow, ncol = to_dig.pop()
        if (nrow, ncol) in seen:
          continue
        seen.add((nrow, ncol))
        nneigh = self.num_neighbors[(nrow, ncol)]
        self.board[(nrow, ncol)] = nneigh
        self.dug_count += 1
        if nneigh == 0:
          for drow in (nrow - 1, nrow, nrow + 1):
            for dcol in (ncol - 1, ncol, ncol + 1):
              if not self.valid_position(drow, dcol):
                continue
              if self.board[(drow, dcol)] == CellValue.UNKNOWN:
                to_dig.append((drow, dcol))
    self.dug_count += 1
    if self.has_won():
      for mrow, mcol in self.mine_positions:
        self.board[(mrow, mcol)] = CellValue.FLAG
    return True

  def neighborhood(self, row: int, col: int, radius: int = 2) -> list[int]:
    """Row-major ordering of what the board looks like centered at (r, c)"""
    # Returns list of ints representing cell values.
    vals = []
    for drow in range(row - radius, row + radius + 1):
      for dcol in range(col - radius, col + radius + 1):
        if self.ValidPosition(drow, dcol):
          vals.append(int(self.board[(drow, dcol)]))
        else:
          vals.append(int(CellValue.OUT_OF_BOUNDS))
    return vals

  def num_flagged(self) -> int:
    """The number of flags placed."""
    return self.flag_count

  def num_unflagged(self) -> int:
    """The number of mines on the board minues the number of flags planted."""
    return len(self.mine_positions) - self.flag_count

  def num_mines_total(self) -> int:
    """Total number of mines buried on the board, both flagged and unflagged."""
    return len(self.mine_positions)

  def has_died(self) -> bool:
    """Is this board in a 'player died' state?"""
    # TODO: make more attributes private, with public read-only properties
    return self.dead

  def has_won(self) -> bool:
    """Is this board in a 'player has won' state?"""
    # WARNING!! IGNORES FLAGS!!
    return (len(self.board) - self.dug_count) == self.num_mines_total()

  def print(self, include_ticks: bool = False) -> None:
    print(f"Dig Count: {self.dug_count}")
    print(f"Mines: {self.num_mines_total()}\n")
    # Print a row of ticks above the board:
    if include_ticks:
      print(" " * (len(str(self.num_rows)) + 2), end='')
      col = 0
      out_str = ""
      while col < self.num_cols:
        if col % 3 == 0:
          addition = str(col)
          if len(addition) == 1:
            addition += ' '
        else:
          addition = '  '
        out_str += addition
        col += 1
      print(out_str, end='\n')
    for row in range(self.num_rows):
      # Print a single tick to the left of the board:
      if include_ticks:
        n = len(str(self.num_rows))
        print(("%d" % (row,)).rjust(n), end='  ')
      for col in range(self.num_cols):
        cell_value = self.board[(row, col)]
        ch = _display_cell(cell_value)
        print(ch, end=' ')
      print('')
    # Print a row of ticks below the board:
    if include_ticks:
      print(" " * (len(str(self.num_rows)) + 2), end='')
      col = 0
      out_str = ""
      while col < self.num_cols:
        if col % 3 == 0:
          addition = str(col)
          if len(addition) == 1:
            addition += ' '
        else:
          addition = '  '
        out_str += addition
        col += 1
      print(out_str, end='\n')
    self.recently_poked = []

  def as_emoji(self) -> str:
    """Returns a game board rendered as emoji."""
    unicode_point_a = 0x24b6
    unicode_point_1 = 0x2474
    tweet_board = (
      '⬛' + 
      ''.join(' ' + chr(unicode_point_1 + i) for i in range(self.num_cols)) + 
      '\n'
    )
    for row_id in range(self.num_rows):
      row = [
        _display_cell(self.board[(row_id, col_id)], use_emoji=True)
        for col_id in range(self.num_cols)
      ]
      tweet_board += (chr(unicode_point_a + row_id) + "".join(row) + "\n")
    return tweet_board


if __name__ == "__main__":
  # Demo usage:
  if 'm' in sys.argv:
    ms_game = MinesweeperGame.intermediate()
  elif 'h' in sys.argv:
    ms_game = MinesweeperGame.expert()
  else:
    ms_game = MinesweeperGame.beginner()

  print("Welcome to minesweeper!", end="\n\n")
  moves = 1
  ms_game.print(include_ticks=True)
  print(ms_game.as_emoji())
  print("\n")
  while not ms_game.has_died() and not ms_game.has_won():
    row = int(input("Row: "))
    col = int(input("Col: "))
    print(f"Move {moves}: [{row}, {col}]:", end=" ")
    print(ms_game.num_neighbors[(row, col)])
    if not ms_game.dig(row, col):
      print("   DIED!!\n")
    else:
      print('  (... whew...)\n')
    ms_game.print(include_ticks=True)
    print(ms_game.as_emoji())
    print("\n\n")
    moves += 1
  if ms_game.has_won():
    print("YOU WIN!!!")
