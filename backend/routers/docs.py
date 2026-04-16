from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter

router = APIRouter(prefix="/api/docs", tags=["docs"])


def _read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


@router.get("/manual")
async def get_manual():
    docs_root = Path(__file__).resolve().parents[2] / "docs"
    specs_path = docs_root / "specs.md"
    agent_specs_root = docs_root / "agent-specs"
    agent_spec_paths = sorted(agent_specs_root.glob("*.md"))

    sections: list[dict[str, str]] = []
    if specs_path.exists():
        sections.append(
            {
                "id": "manual",
                "category": "manual",
                "title": "Project Operational Manual",
                "content": _read_text(specs_path),
            }
        )

    for path in agent_spec_paths:
        stem = path.stem
        sections.append(
            {
                "id": stem,
                "category": "agent_spec",
                "title": f"Agent Spec: {stem}",
                "content": _read_text(path),
            }
        )

    combined_markdown = "\n\n---\n\n".join(
        f"# {section['title']}\n\n{section['content']}" for section in sections
    )

    return {"sections": sections, "content": combined_markdown}
