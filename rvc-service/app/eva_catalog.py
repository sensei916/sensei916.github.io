"""Derive the EVA publishing marker from operator-installed metadata.

This is an operator attestation, not a determination of intellectual property
rights. Never download or deserialize a checkpoint while listing models.
"""

import hashlib
import re
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit

EVA_COLLECTION_ID = "eva"
_UNVERIFIED = {"unknown", "unverified", "other", "none", "unlicensed", "user-provided-authorized-audio"}


@lru_cache(maxsize=32)
def _checkpoint_sha256(path: Path, identity: tuple[int, ...]) -> str:
    # identity invalidates cached hashes after an operator replaces the file.
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def approved_eva_checkpoint(model_id: str, path: Path, metadata: dict) -> bool:
    if (metadata.get("collectionId") != EVA_COLLECTION_ID
        or metadata.get("evaAuthorized") is not True
        or metadata.get("trained", False) is not False
        or model_id.startswith("trained-")):
        return False
    license_name = metadata.get("license")
    source = metadata.get("source")
    version = metadata.get("modelVersion")
    if (not isinstance(license_name, str) or not 1 <= len(license_name.strip()) <= 120
        or license_name.strip().casefold() in _UNVERIFIED
        or not isinstance(source, str) or not 1 <= len(source) <= 500
        or not isinstance(version, str)):
        return False
    digest = re.fullmatch(r"(?:sha256:)?([a-f0-9]{64})", version, re.IGNORECASE)
    if not digest:
        return False
    try:
        url = urlsplit(source)
        if url.scheme != "https" or not url.hostname or url.username is not None or url.password is not None:
            return False
        st = path.stat()
        if not path.is_file() or not st.st_size:
            return False
        identity = (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns)
        return _checkpoint_sha256(path, identity) == digest.group(1).lower()
    except (OSError, ValueError):
        return False
