"""
Book log CLI.

Commands to implement:
  add <title> --author AUTHOR [--notes TEXT]
  list [--status STATUS] [--author AUTHOR] [--sort FIELD]
  start <id>         (set status → reading; record today as started date)
  finish <id>        (set status → done; record today as finished date)
  rate <id> <rating> (set rating 1-5)

All commands should use StorageBackend to load/save, filters for filtering,
and formatter for display.
"""

# TODO: implement the CLI using argparse
