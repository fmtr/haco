"""

Observability and logging setup for the haco library.

"""
from corio import debug, logs

from haco.paths import paths

debug.trace()

logger = logs.from_paths(paths)
