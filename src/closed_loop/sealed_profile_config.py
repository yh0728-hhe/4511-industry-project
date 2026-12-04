"""Claude standalone draft; Codex hardened blank paths and exact end matching. No I/O."""
import re

_URL_RE = re.compile(
    r"^https://www\.ycombinator\.com/companies/[a-z0-9][a-z0-9-]{0,199}$"
)
_SHA_RE = re.compile(r"^[0-9a-f]{64}$")
_CONTROL_RE = re.compile(r"[\x00-\x1f\x7f]")

_REQUIRED_KEYS = frozenset(
    {"manifest_path", "trusted_manifest_sha256", "original_url"}
)


def validate_sealed_profile_config(value):
    if value is None:
        return None

    if type(value) is not dict:
        raise ValueError("Invalid sealed profile config.")

    if set(value.keys()) != _REQUIRED_KEYS:
        raise ValueError("Invalid sealed profile config.")

    manifest_path = value["manifest_path"]
    trusted_manifest_sha256 = value["trusted_manifest_sha256"]
    original_url = value["original_url"]

    if (
        type(manifest_path) is not str
        or type(trusted_manifest_sha256) is not str
        or type(original_url) is not str
    ):
        raise ValueError("Invalid sealed profile config.")

    if not manifest_path.strip() or len(manifest_path) > 4096:
        raise ValueError("Invalid sealed profile config.")

    if _CONTROL_RE.search(manifest_path) is not None:
        raise ValueError("Invalid sealed profile config.")

    if _SHA_RE.fullmatch(trusted_manifest_sha256) is None:
        raise ValueError("Invalid sealed profile config.")

    if _URL_RE.fullmatch(original_url) is None:
        raise ValueError("Invalid sealed profile config.")

    return {
        "manifest_path": manifest_path,
        "trusted_manifest_sha256": trusted_manifest_sha256,
        "original_url": original_url,
    }
