"""Public RID cognitive interfaces.

Applications should import cognitive capabilities from this stable, unversioned
namespace. Version-specific implementation modules remain private to the RID
package provider and must not appear in application code or documentation.
"""
from rid_v3.cognition import *  # noqa: F401,F403
from rid_v3.cognition import __all__
