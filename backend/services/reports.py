"""Exports use the same authorization, source and filter rules as the UI."""
import csv
import io
from collections import Counter, defaultdict
from datetime import datetime, timezone
from html import escape

from fastapi import HTTPException
from fastapi.responses import HTMLResponse, StreamingResponse

from repositories import predictions
from services.access import verify_project_access
from services.connectors import source_info
from services.log_scope import LOG_ORDER, log_query, monitor_scope
from services.prediction_fields import EMOTIONS, emotion_of


def _emotion(row):
    corrected = row.get("emotion_corrected")
    return corrected if corrected in EMOTIONS else emotion_of(row)


def _time(value):
    return value.isoformat() if hasattr(value, "isoformat") else str(value or "")


def _csv_rows(cursor):
    output = io.StringIO()
    writer = csv.writer(output)
    fields = ("text", "sentiment", "emotion", "rating", "app_version",
              "timestamp", "project_id", "source", "source_epoch", "model_version")
    yield "\ufeff"
    writer.writerow(fields)
    yield output.getvalue()
    for row in cursor:
        output.seek(0)
        output.truncate()
        row.update(emotion=_emotion(row), timestamp=_time(row.get("timestamp")),
                   sentiment=row.get("sentiment_corrected") or row.get("sentiment"))
        writer.writerow([row.get(field) for field in fields])
        yield output.getvalue()


def export_csv_report(project_id, sentiment=None, limit=0, db=None, current_user=None,
                      scope="history", source=None, emotion=None):
    if limit < 0:
        raise HTTPException(422, "Invalid export limit")
    query = log_query(project_id, db, current_user, scope, emotion, source, sentiment)
    cursor = predictions.find(query).sort(LOG_ORDER)
    if limit:
        cursor = cursor.limit(limit)
    name = f"project_{project_id}_export" if project_id else "global_intelligence_logs"
    return StreamingResponse(_csv_rows(cursor), media_type="text/csv",
                             headers={"Content-Disposition": f"attachment; filename={name}.csv"})


def export_global_csv(sentiment=None, limit=0, current_user=None, source=None, emotion=None):
    return export_csv_report(0, sentiment, limit, current_user=current_user,
                             source=source, emotion=emotion)


def _table(headers, rows):
    head = "".join(f"<th>{escape(str(h))}</th>" for h in headers)
    body = "".join("<tr>" + "".join(f"<td>{escape(str(v))}</td>" for v in row)
                   + "</tr>" for row in rows)
    return f"<div><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>"


def generate_professional_report(project_id, db, current_user):
    if not project_id:
        raise HTTPException(422, "Choose a workspace")
    project = verify_project_access(project_id, current_user, db)
    info = source_info(project_id, db, current_user)
    labels = (*EMOTIONS, "unclassified")
    counts, ratings, versions = Counter(), Counter(), Counter()
    months, examples = defaultdict(Counter), {}
    for row in predictions.find(monitor_scope(project)).sort(LOG_ORDER):
        label = _emotion(row) or "unclassified"
        counts[label] += 1
        month = _time(row.get("timestamp"))[:7] or "Unknown"
        months[month][label] += 1
        ratings[str(row.get("rating") or "Unrated")] += 1
        versions[str(row.get("app_version") or "Unknown")] += 1
        examples.setdefault(label, row.get("text") or "")
    total = sum(counts.values())
    meta = [("Workspace", project.name), ("Platform", info["platform"] or info["strategy"]),
            ("Application ID", info["app_id"]), ("Market", "US" if info["strategy"] == "crawler" else None),
            ("Last Sync", info["last_sync"]), ("Report Time", datetime.now(timezone.utc).isoformat())]
    report = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Emotion Monitoring Report</title><style>
body{max-width:1060px;margin:auto;padding:24px;color:#112138;font:16px system-ui}
h2{color:#00775c;margin-top:2em}div{overflow:auto}table{border-collapse:collapse;width:100%}
td,th{text-align:left;padding:10px;border-bottom:1px solid #dde5ea}th{background:#eef8f6}
meter{width:45%;margin-left:1em}p,td{overflow-wrap:anywhere}
</style><body><h1>Emotion Monitoring Report</h1>"""
    report += "".join(f"<p><b>{k}:</b> {escape(str(v or '—'))}</p>" for k, v in meta)
    report += f"<h2>Overview</h2><p>Total reviews: {total}</p>"
    if not total:
        report += "<p>No monitoring data yet. Sync the app or send a webhook.</p>"
    report += "<h2>Emotion Distribution</h2>"
    for label in labels:
        n = counts[label]
        report += (f"<p>{label}: {n} ({n / max(total, 1):.2%})"
                   f'<meter max="{max(total, 1)}" value="{n}"></meter></p>')
    report += "<h2>Emotion Trends</h2>" + _table(("Month", *labels), (
        (month, *(group[label] for label in labels)) for month, group in sorted(months.items())))
    report += "<h2>Rating Distribution</h2>" + _table(("Stars", "Reviews"), sorted(ratings.items()))
    report += "<h2>Application Version Analysis</h2>" + _table(("Version", "Reviews"), versions.most_common())
    report += "<h2>Representative Reviews</h2>" + _table(("Emotion", "Latest review"), examples.items())
    return HTMLResponse(report + "</body></html>", headers={
        "Content-Disposition": f"attachment; filename=monitoring-{project_id}.html"})
