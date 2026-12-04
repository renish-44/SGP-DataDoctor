import json
import uuid
from pathlib import Path
from typing import Tuple
import pandas as pd
from fastapi import HTTPException, UploadFile, status

from ..config import get_settings
from .validators import ensure_safe_path, sanitize_filename, validate_file_extension


def load_dataframe(file_path: Path, file_format: str | None = None) -> pd.DataFrame:
    if not file_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dataset file not found on storage.",
        )

    ext = (file_format or file_path.suffix).lower()
    if not ext.startswith("."):
        ext = f".{ext}"

    try:
        if ext == ".csv":
            try:
                df = pd.read_csv(file_path)
            except UnicodeDecodeError:
                df = pd.read_csv(file_path, encoding="latin-1")
        elif ext == ".xlsx":
            df = pd.read_excel(file_path, engine="openpyxl")
        elif ext == ".xls":
            df = pd.read_excel(file_path, engine="xlrd")
        elif ext == ".json":
            with open(file_path, "r", encoding="utf-8") as fh:
                raw = json.load(fh)
            if isinstance(raw, list):
                df = pd.DataFrame(raw)
            elif isinstance(raw, dict):
                if all(isinstance(v, list) for v in raw.values()):
                    df = pd.DataFrame(raw)
                else:
                    df = pd.json_normalize(raw)
            else:
                raise ValueError("JSON root must be an object or array of records.")
        else:
            raise ValueError(f"Unsupported format: {ext}")
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to parse dataset file: {exc}",
        ) from exc

    if df.empty or len(df.columns) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded dataset is empty or contains no columns.",
        )

    return df


async def save_uploaded_dataset(file: UploadFile, user_id: str) -> Tuple[Path, str, str, int, pd.DataFrame]:
    settings = get_settings()
    ext = validate_file_extension(file.filename or "")
    safe_name = sanitize_filename(file.filename or f"dataset{ext}")

    content = await file.read()
    size_bytes = len(content)
    if size_bytes == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )
    if size_bytes > settings.max_upload_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE_MB} MB.",
        )

    user_dir = ensure_safe_path(settings.UPLOAD_DIR, settings.UPLOAD_DIR / user_id)
    user_dir.mkdir(parents=True, exist_ok=True)

    stored_filename = f"{uuid.uuid4().hex}_{safe_name}"
    dest_path = ensure_safe_path(user_dir, user_dir / stored_filename)
    dest_path.write_bytes(content)

    try:
        df = load_dataframe(dest_path, ext)
    except Exception:
        dest_path.unlink(missing_ok=True)
        raise

    return dest_path, stored_filename, ext.lstrip("."), size_bytes, df


def remove_file_safely(base_dir: Path, path_str: str | None) -> None:
    if not path_str:
        return
    try:
        target = ensure_safe_path(base_dir, Path(path_str))
        if target.exists() and target.is_file():
            target.unlink()
    except Exception:
        pass
