"""Os testes não leem o .env da máquina nem gravam em disco."""
import os

os.environ["CYBERALERTA_DISABLE_DOTENV"] = "1"
os.environ["STORAGE_BACKEND"] = "memory"
os.environ.setdefault("APP_ENV", "test")
