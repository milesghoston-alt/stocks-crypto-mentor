#!/usr/bin/env python3
"""Launcher for Stocks and Crypto Mentor."""

import sys


def _check_python() -> None:
    if sys.version_info < (3, 10):
        print("Stocks and Crypto Mentor needs Python 3.10 or newer.")
        print("You have Python %d.%d. Install Python 3.12 from python.org, then try again."
              % (sys.version_info.major, sys.version_info.minor))
        raise SystemExit(1)


def main() -> int:
    _check_python()
    from mentor.cli import main as cli_main
    return cli_main()


if __name__ == "__main__":
    raise SystemExit(main())
