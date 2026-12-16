"""`python3 tools/pods run|status|strays <list.json>` (docs/pods.md)."""

import os
import sys

# Python put this folder itself on sys.path; its parent is what makes `pods` a package.
sys.path[0] = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

from pods.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
