"""
CLI Entry Point for Resume Parser Agent and Fit Scorer.
Uses Rich for terminal formatting and outputs grounded JSON candidate profile.
"""

import argparse
import os
import sys
import json
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.style import Style

from src.extractor import extract_text_from_file, ExtractionError
from src.segmenter import segment_resume_text
from src.field_parser import parse_fields
from src.scorer import evaluate_jd_fit
from src.models import CandidateProfile, FieldStatus, MatchStatus

console = Console()


def parse_args():
    parser = argparse.ArgumentParser(
        description="Grounded, Zero-Hallucination Resume Parser & Job Description Fit Scorer"
    )
    parser.add_argument(
        "--file", "-f",
        required=True,
        help="Path to candidate resume file (.pdf or .docx)"
    )
    parser.add_argument(
        "--jd", "-j",
        required=True,
        help="Path to Job Description text file (.txt)"
    )
    parser.add_argument(
        "--json", "-o",
        default="output/profile.json",
        help="Output path to save structured profile JSON (default: output/profile.json)"
    )
    return parser.parse_args()


def main():
    args = parse_args()

    resume_path = args.file
    jd_path = args.jd
    output_json_path = args.json

    # Validate file presence
    if not os.path.exists(resume_path):
        console.print(f"[bold red]ERROR:[/bold red] Resume file not found at '{resume_path}'")
        sys.exit(1)

    if not os.path.exists(jd_path):
        console.print(f"[bold red]ERROR:[/bold red] JD file not found at '{jd_path}'")
        sys.exit(1)

    # 1. Step 1: Read JD
    with open(jd_path, "r", encoding="utf-8") as f:
        jd_text = f.read()

    # 2. Step 2: Extract Resume Text
    try:
        raw_text = extract_text_from_file(resume_path)
    except ExtractionError as ee:
        console.print(f"\n[bold white on red] EXTRACTION ERROR [/bold white on red] [red]{str(ee)}[/red]\n")
        sys.exit(1)

    # 3. Step 3: Segment Resume Text
    sections = segment_resume_text(raw_text)

    # 4. Step 4: Parse 10 Fixed Fields
    fields = parse_fields(sections, raw_text)

    # 5. Step 5: Score Fit against JD
    profile: CandidateProfile = evaluate_jd_fit(resume_path, fields, jd_text)

    # 6. Render Terminal Output with Rich
    _render_results(profile)

    # 7. Write Structured Output JSON
    output_dir = os.path.dirname(output_json_path)
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir, exist_ok=True)

    with open(output_json_path, "w", encoding="utf-8") as f:
        f.write(profile.model_dump_json(indent=2))

    console.print(f"\n[bold green]✓ Structured profile JSON saved to:[/bold green] [cyan]{output_json_path}[/cyan]\n")


def _render_results(profile: CandidateProfile):
    # Candidate Header Summary
    name_field = next((f for f in profile.fields if f.field_id == "NAME-01"), None)
    candidate_name = name_field.value if name_field and name_field.status == FieldStatus.FOUND else "Unknown Candidate"

    score_color = "green" if profile.fit_score >= 70.0 else "yellow" if profile.fit_score >= 40.0 else "red"

    header_panel = Panel(
        f"[bold white]Candidate:[/bold white] [bold cyan]{candidate_name}[/bold cyan]\n"
        f"[bold white]Source File:[/bold white] {profile.source_file}\n"
        f"[bold white]Overall JD Fit Score:[/bold white] [{score_color}]{profile.fit_score}%[/{score_color}]",
        title="[bold blue]Resume Parser & Fit Scorer Results[/bold blue]",
        border_style="blue"
    )
    console.print(header_panel)

    # Table 1: 10 Parsed Fields
    field_table = Table(title="10 Fixed Extracted Candidate Fields", show_header=True, header_style="bold magenta")
    field_table.add_column("Field ID", style="cyan", width=14)
    field_table.add_column("Category", style="dim", width=14)
    field_table.add_column("Status", width=12)
    field_table.add_column("Value / Reason", width=30)
    field_table.add_column("Evidence", style="dim", width=30)

    for field in profile.fields:
        if field.status == FieldStatus.FOUND:
            status_str = "[bold green]FOUND[/bold green]"
            val_str = field.value or ""
            ev_str = field.evidence or ""
        elif field.status == FieldStatus.AMBIGUOUS:
            status_str = "[bold yellow]AMBIGUOUS[/bold yellow]"
            val_str = field.log_reason or ""
            ev_str = "-"
        else:
            status_str = "[bold red]NOT_FOUND[/bold red]"
            val_str = f"[dim]{field.log_reason}[/dim]"
            ev_str = "-"

        field_table.add_row(field.field_id, field.category, status_str, val_str, ev_str)

    console.print(field_table)

    # Table 2: JD Fit Report Items
    fit_table = Table(title="Itemized JD Requirement Fit Report", show_header=True, header_style="bold yellow")
    fit_table.add_column("Requirement", style="white", width=35)
    fit_table.add_column("Match Status", width=14)
    fit_table.add_column("Explanation / Evidence Ref", width=40)
    fit_table.add_column("Confidence", width=12)

    for item in profile.fit_report:
        if item.match_status == MatchStatus.MATCHED:
            status_str = "[bold green]MATCHED[/bold green]"
        elif item.match_status == MatchStatus.PARTIAL:
            status_str = "[bold yellow]PARTIAL[/bold yellow]"
        else:
            status_str = "[bold red]MISSING[/bold red]"

        explanation_str = f"{item.explanation}\n[dim]Ref: {item.evidence_ref or 'None'}[/dim]"
        conf_str = f"{int(item.confidence * 100)}%"

        fit_table.add_row(item.requirement, status_str, explanation_str, conf_str)

    console.print(fit_table)


if __name__ == "__main__":
    main()
