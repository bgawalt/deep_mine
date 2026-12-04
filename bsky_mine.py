"""Run the "Hourly Mines game.

Example usage:

  $ python bsky_mine.py bgsky.config.json
"""


import sys
import time

import bgsky_202612


def main():
  creds = bgsky_202612.Credentials.from_jsonfile(sys.argv[1])

  builder = bgsky_202612.PostBuilder(creds)
  builder.add_text(
    'I will quote tweet the longest reply this receives'
  )
  post1 = builder.post()
  print(post1)

  for i in range(60):
    time.sleep(1)
    print(i + 1, end=', ', flush=True)

  replies = bgsky_202612.get_replies(post1.uri)
  max_len = 0
  best_post = None
  for reply in replies:
    curr_len = len(reply.post.text)
    if curr_len > max_len:
      max_len = curr_len
      best_post = reply
  

  builder = bgsky_202612.PostBuilder(creds)
  builder.add_text('This reply was longest:')
  builder.quoting(best_post.post.id_)
  print(builder.post())


if __name__ == '__main__':
  main()