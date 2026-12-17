# Futoshiki Blitz: Fastest Inequality Grid Solver

[![make.fun bounty](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![rank](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/Hasanrdp/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/rank.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![reward](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/Hasanrdp/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/reward.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)

Entry for the [make.fun bounty](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989):
solve batches of Futoshiki puzzles (Latin squares with inequality
clues, N from 4 to 8, up to 32 puzzles per file) in the least CPU time.

## How it works

`main.py` keeps each cell's possible values as a bitmask and propagates
with a work queue:

- a cell reduced to one value removes that value from its row and column;
- every inequality `a < b` trims `a` below `b`'s largest remaining value
  and `b` above `a`'s smallest, so bounds travel through empty cells;
- longest inequality chains floor and cap cells before search starts;
- hidden singles (a value with one home left in a row or column) are
  forced with a bitwise once/twice tally;
- search branches on the cell with the fewest remaining values,
  largest value first, copying the small mask list per branch.

It reads the batch from `/input/<id>.in` (or `MAKEFUN_INPUT_DIR`) and
writes the solved grids to `/output/<id>.out` (or `MAKEFUN_OUTPUT_DIR`);
run by hand with no input directory it reads standard input instead.

Validated against the kit's three public examples and against generated
minimal-clue puzzles of every size, including 8x8 batches with many
inequalities and batches with none.
