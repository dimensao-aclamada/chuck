"""
Expense tracker CLI.

Commands to implement:
  add <amount> [--category CATEGORY] [--date YYYY-MM-DD] [--desc TEXT]
  list [--category CATEGORY] [--from YYYY-MM-DD] [--to YYYY-MM-DD] [--sort FIELD]
  summary [--from YYYY-MM-DD] [--to YYYY-MM-DD]

All commands should use StorageBackend to load/save, filters for filtering,
reports for aggregation, and formatter for display.

Note: <amount> is provided as dollars (e.g. 12.50). The model stores amount_cents
as an integer — you will need to convert on input and output.
"""

# TODO: implement the CLI using argparse
