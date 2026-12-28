"""Public RIDPy import facade.

The implementation currently lives in the internal rid_v3 package.
Users of the stable distribution should import the public API from ridpy.
"""

import rid_v3 as _implementation
from rid_v3 import *

# Keep experimental submodules reachable as ridpy.<module> while retaining
# the implementation package's single source tree.
__path__ = _implementation.__path__
__all__ = _implementation.__all__
