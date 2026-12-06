# DeepMine

A suite that takes the game of
[Minesweeper](https://en.wikipedia.org/wiki/Minesweeper_(video_game)) and:

1.  Plays it on the command line ([`minesweeper.py`](doc/minesweeper.md))
2.  Plays it on Bluesky `bsky_mine.py` (TODO: document?)
3.  Machine-learns an agent that can play on its own
    ([`deep_mine.py`](doc/deep_mine.md))

My Bluesky account for this is
[@minesweeper.gawalt.com](https://bsky.app/profile/minesweeper.gawalt.com).

## TODO

*  Docs etc
    *  Move instructions at minesweeper.gawalt.com/index.html to this repo.
    *  Banner image for bsky account
    *  GenAI disclosure (not using an agent/llm outside of whatever shows up
        as a google search AI Overview summary)
*  Game play
    *  [P0] Move to stateless process, store state in sqlite
    *  Display mines & flags count
    *  Put explosion on clicked bomb and reveal other bombs on lose
    *  Disqualify multiple submission
    *  Put the revealed tile next to the move
*  Game history [P0]
    *  Table schema (what must i know about the last game bweet to get replies)
    *  Reply to Move N with a quote tweet of Move N+1
*  Player track Record:
    *  Table schema (did, num guesses, num safe)
    *  Table update
    *  Sample scheme:
        *  `random.betavariate`
        *  Prior: two guesses at the population mean
    *  Like replies that parse to a valid grid point
*  BGSky:
    *  Check for dozens of replies
    *  Support likes
    *  Support replies
    *  [P2] Support mentions


## Setup

Currently running on Python 3.14.4 on my home laptop, the only external
dependency right now is `requests`, used to power `bgsky.py` to post to BlueSky:

```
$ pip install --upgrade requests
```

That puts me at:

```
$ pip freeze
certifi==2026.11.20
charset-normalizer==3.5.3
idna==3.21
requests==2.34.2
urllib3==2.8.0
```


## `minesweeper.py`

`minesweeper.py` has a class, `MinesweeperGame`, that handles the play of an
individual game of Minesweeper.  It also has a `main()` routine, too, so you can
just start playing Minesweeper in the console:

```
$ python minesweeper.py [difficulty]
```

where using the character `m` for `difficulty` launches a medium-difficulty
game, and `h` launches a hard game. (Any other character, or omitting the
character, launches the default: an easy game.)

See [minesweeper.md](doc/minesweeper.md) for a full explainer.


## `bsky_mine.py`

This plays a game of Minesweeper on Bluesky.  With the config file I am using,
it plays under the account
[@minesweeper.gawalt.com](https://bsky.app/profile/minesweeper.gawalt.com).

TODO: write doc/bsky_mine.py?


## `deep_mine.py`

`deep_mine.py` provides a base class, `DeepMine`, which represents an agent
capable of playing a game of Minesweeper.  An individual agent relies on a
SQLite3 database for recording game outcomes, as well as an integer radius value
to use when asking a game board for neighborhood information.

The idea is someday, I'll implement a variety of learners that make use of this
basic framework, and then somehow show off their ability to learn and master
minesweeping.  Still a work in progress!

See [deep_mine.md](doc/deep_mine.md) for a full explainer.
