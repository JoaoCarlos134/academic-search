import os
import tempfile

# academic_search.cache opens (and migrates) its database on import. Point it at
# a throwaway file before any test module imports it.
os.environ["CACHE_DB"] = os.path.join(tempfile.mkdtemp(), "test_cache.db")
