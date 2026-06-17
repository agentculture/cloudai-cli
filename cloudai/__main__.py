"""Entry point for ``python -m cloudai``."""

from __future__ import annotations

import sys

from cloudai.cli import main

if __name__ == "__main__":
    sys.exit(main())
