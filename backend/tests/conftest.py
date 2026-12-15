import os
import tempfile

# Must be set before the app is imported: settings are read at import time.
# Default: a temp SQLite file. Set TEST_DATABASE_URL to run against Postgres, e.g.
#   TEST_DATABASE_URL=postgresql://postgres:pw@localhost:55432/postgres
_tmp = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = os.getenv("TEST_DATABASE_URL", f"sqlite:///{_tmp}/test.db")
os.environ["ADMIN_PASSWORD"] = "test-password"
