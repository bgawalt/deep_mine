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
    'No one replied to that last one, but I did learn numerals work in hashtags'
  )
  post1 = builder.post()
  print(post1)
  
  time.sleep(45)

  replies = bgsky_202612.get_replies(post1.uri)
  if not replies:
    raise RuntimeError('No replies found')

  builder = bgsky_202612.PostBuilder(creds)
  builder.add_text('Someone did reply!! Please see ')
  builder.add_hashtag('JamesBond007')
  builder.add_text(' in theaters.')
  builder.quoting(replies[0].post.id_)
  print(builder.post())


if __name__ == '__main__':
  main()