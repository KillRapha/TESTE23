from app.infrastructure.storage.factory import get_storage
from app.infrastructure.storage.local import LocalStorage
from app.infrastructure.storage.s3 import S3Storage

__all__ = ["LocalStorage", "S3Storage", "get_storage"]
