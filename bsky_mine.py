"""Run the "Hourly Mines game.

Example usage:

  $ python bsky_mine.py bgsky.config.json
"""


import datetime
import sqlite3
import sys

import bgsky_202612
import data_mine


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
  move = data_mine.Move.parse(
    move_str, game_state.game.num_rows, game_state.game.num_cols)
  if move is None:
    raise ValueError('Bad move: ' + move_str)
  
  row = move.position.row
  col = move.position.col
  if move.command == data_mine.Command.DIG:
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