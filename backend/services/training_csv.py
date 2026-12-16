"""Validate the entire labeled batch before sending anything to the trainer."""
import csv
import hashlib
import unicodedata

from fastapi import HTTPException

from services.ingestion import _csv_lines

LABELS = ("joy", "sadness", "fear", "anger", "disgust", "surprise", "contempt", "no_emotion")
MAX_BYTES = 1024 * 1024
MAX_ROWS = 250


def review_key(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def parse_training_csv(file):
    if not (file.filename or "").lower().endswith(".csv"):
        raise HTTPException(422, "Choose a .csv file.")
    raw = file.file.read(MAX_BYTES + 1)
    return parse_bytes(raw)


def parse_bytes(raw):
    if len(raw) > MAX_BYTES:
        raise HTTPException(413, "Maximum CSV size: 1 MiB.")
    try:
        decoded = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise HTTPException(422, "Save the CSV as UTF-8.") from exc
    reader = csv.reader(_csv_lines(decoded), strict=True)
    seen, rows, errors = {}, [], []
    count = 0
    try:
        if next(reader, None) != ["text", "emotion"]:
            raise HTTPException(422, "Expected exactly two columns: text,emotion")
        while True:
            line = reader.line_num + 1
            row = next(reader, None)
            if row is None:
                break
            count += 1
            if count > MAX_ROWS:
                raise HTTPException(422, f"Maximum {MAX_ROWS} reviews. Split this file.")
            if len(row) != 2:
                errors.append(f"Row {line}: expected two fields.")
                continue
            text, label = (v.strip() for v in row)
            if not text or len(text) > 512 or "\x00" in text:
                errors.append(f"Row {line}: text must be 1–512 characters without NUL.")
                continue
            if label not in LABELS:
                errors.append(f"Row {line}: expected one of {', '.join(LABELS)}.")
                continue
            key = review_key(text)
            if key in seen:
                if seen[key][1] != label:
                    errors.append(f"Row {line}: conflicting label with row {seen[key][0]}.")
                continue
            seen[key] = (line, label)
            rows.append([line, text, LABELS.index(label)])
    except csv.Error as exc:
        raise HTTPException(422, f"Row {reader.line_num}: malformed CSV.") from exc
    if errors or not rows:
        raise HTTPException(422, " ".join(errors[:10]) or "CSV has no training rows.")
    return dict(rows=rows, total=count, file_sha=hashlib.sha256(raw).hexdigest())
