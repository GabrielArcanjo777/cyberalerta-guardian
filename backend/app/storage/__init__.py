from app.storage.config import storage_config
from app.storage.sqlite import SQLiteConnection, Storage

# STORAGE_BACKEND=memory usa o mesmo código com um banco que some ao desligar.
storage = Storage(
    SQLiteConnection(storage_config.sqlite_path() if storage_config.storage_backend == "sqlite" else ":memory:")
)

__all__ = ["SQLiteConnection", "Storage", "storage"]
