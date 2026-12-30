"""Run the bundled Homonymos command line: python3 scripts/hm.py candidates FILE ..."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from homonymos.cli import main

sys.exit(main())
