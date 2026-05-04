#!/usr/bin/env python3
"""Build a Markdown index for deployment releases and the current deployment snapshot."""

from __future__ import annotations

import argparse
import re
from pathlib import Path


KEY_PATTERNS = {
    "generated_at": re.compile(r"^- Generated at: `(.+)`$"),
    "dataset_source": re.compile(r"^- Train dataset source: `(.+)`$"),
    "sentiment_model_source": re.compile(r"^- Sentiment deploy model source: `(.+)`$"),
    "user_need_model_source": re.compile(r"^- User-need deploy model source: `(.+)`$"),
    "benchmark_report_source": re.compile(r"^- Benchmark report source: `(.+)`$"),
    "finalization_report_source": re.compile(r"^- Finalization report source: `(.+)`$"),
    "sentiment_label": re.compile(r"^- Sentiment: `(.+)`$"),
    "user_need_label": re.compile(r"^- User need: `(.+)`$"),
}


def project_root() -> Path:
    return Path(__file__).resolve().parents[1]


def parse_manifest(path: Path) -> dict[str, str]:
    data: dict[str, str] = {
        "manifest_path": str(path),
        "release_name": path.parent.name,
    }
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        for key, pattern in KEY_PATTERNS.items():
            match = pattern.match(stripped)
            if match:
                data[key] = match.group(1)
    return data


def basename(value: str) -> str:
    if not value:
        return ""
    return Path(value).name


def write_index(output_path: Path, current_info: dict[str, str] | None, releases: list[dict[str, str]]) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as handle:
        handle.write("# Deployment release index\n\n")

        if current_info is not None:
            handle.write("## Current deployment\n\n")
            handle.write(f"- Manifest: `{current_info.get('manifest_path', '')}`\n")
            handle.write(f"- Generated at: `{current_info.get('generated_at', '')}`\n")
            handle.write(f"- Dataset: `{basename(current_info.get('dataset_source', ''))}`\n")
            handle.write(f"- Sentiment model: `{current_info.get('sentiment_label', '')}`\n")
            handle.write(f"- User-need model: `{current_info.get('user_need_label', '')}`\n")
            handle.write(f"- Benchmark: `{basename(current_info.get('benchmark_report_source', ''))}`\n")
            handle.write(f"- Finalization: `{basename(current_info.get('finalization_report_source', ''))}`\n\n")

        handle.write("## Archived releases\n\n")
        handle.write(f"- Total archived releases: `{len(releases)}`\n\n")

        handle.write(
            "| Release | Generated at | Dataset | Sentiment model | User-need model | Benchmark | Finalization | Manifest |\n"
        )
        handle.write("|---|---|---|---|---|---|---|---|\n")
        for item in releases:
            handle.write(
                f"| `{item.get('release_name','')}` | "
                f"`{item.get('generated_at','')}` | "
                f"`{basename(item.get('dataset_source',''))}` | "
                f"`{item.get('sentiment_label','')}` | "
                f"`{item.get('user_need_label','')}` | "
                f"`{basename(item.get('benchmark_report_source',''))}` | "
                f"`{basename(item.get('finalization_report_source',''))}` | "
                f"`{item.get('manifest_path','')}` |\n"
            )


def parse_args() -> argparse.Namespace:
    root = project_root()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--release-root",
        default=str(root / "deployment" / "releases"),
        help="Directory containing archived release folders.",
    )
    parser.add_argument(
        "--current-manifest",
        default=str(root / "deployment" / "current" / "DEPLOYMENT_ARTIFACTS.md"),
        help="Current deployment manifest to include in the index.",
    )
    parser.add_argument(
        "--output",
        default=str(root / "deployment" / "releases" / "INDEX.md"),
        help="Markdown release index output path.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    release_root = Path(args.release_root)
    current_manifest = Path(args.current_manifest)
    output_path = Path(args.output)

    manifests = sorted(release_root.glob("*/DEPLOYMENT_ARTIFACTS.md"))
    release_infos = [parse_manifest(path) for path in manifests]
    release_infos.sort(key=lambda item: item.get("generated_at", ""), reverse=True)

    current_info = parse_manifest(current_manifest) if current_manifest.exists() else None
    write_index(output_path, current_info, release_infos)

    print(f"Release root: {release_root}")
    print(f"Archived releases indexed: {len(release_infos)}")
    if current_info is not None:
        print(f"Current manifest included: {current_manifest}")
    print(f"Index output: {output_path}")


if __name__ == "__main__":
    main()
