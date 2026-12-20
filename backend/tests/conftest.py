import atexit
import os
from pathlib import Path
from tempfile import TemporaryDirectory


_test_data = TemporaryDirectory(prefix="freeze-shield-tests-")
_test_root = Path(_test_data.name)
os.environ["DATABASE_URL"] = f"sqlite:///{(_test_root / 'freeze_shield.db').as_posix()}"
os.environ["UPLOAD_DIR"] = str(_test_root / "uploads")


def _close_test_database() -> None:
    from app.core.database import engine

    engine.dispose()
    _test_data.cleanup()


atexit.register(_close_test_database)
