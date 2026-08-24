#!/usr/bin/env python3
"""
CLI Runner for the Scholarship Intelligence Crawler & Verification Engine.
"""
import argparse
import sys
import os
import json
from tabulate import tabulate
from database.db_manager import DatabaseManager
from crawler.runner import CrawlerOrchestrator


def print_banner():
    print("=" * 80)
    print("    🎓 SCHOLARSHIP INTELLIGENCE CRAWLER & VERIFICATION ENGINE (EDXSO) 🎓")
    print("    Automated Discovery, Extraction, Verification, Scoring & Change Detection")
    print("=" * 80)


def show_statistics(db: DatabaseManager):
    metrics = db.get_metrics()
    print("\n--- SCHOLARSHIP INTELLIGENCE SUMMARY ---")
    summary_table = [
        ["Total Scholarships Discovered", metrics["total_discovered"]],
        ["Verified (Confidence ≥ 95%)", metrics["verified_95_plus"]],
        ["Review Required (Confidence < 95%)", metrics["review_required"]],
        ["Active Scholarships", metrics["active"]],
        ["Expiring Soon (≤ 15 days)", metrics["expiring_soon"]],
        ["Expired / Stale Scholarships", metrics["expired"]],
        ["Average Confidence Score", f"{metrics['avg_confidence']}%"],
        ["Distinct Source Types", metrics["source_types_count"]],
        ["Total Change Audits Recorded", metrics["total_changes_detected"]],
    ]
    print(tabulate(summary_table, headers=["Metric", "Value"], tablefmt="fancy_grid"))

    print("\n--- STATUS BREAKDOWN ---")
    st_table = [[k, v] for k, v in metrics["status_dist"].items()]
    print(tabulate(st_table, headers=["Status", "Count"], tablefmt="rounded_grid"))

    print("\n--- SOURCE TYPE DISTRIBUTION ---")
    src_table = [[k, v] for k, v in metrics["source_type_dist"].items()]
    print(tabulate(src_table, headers=["Source Type", "Count"], tablefmt="rounded_grid"))


def list_scholarships(db: DatabaseManager, limit: int = 30):
    schs = db.get_all_scholarships()
    table_data = []
    for s in schs[:limit]:
        table_data.append([
            s.id,
            s.name[:35] + "..." if len(s.name) > 35 else s.name,
            s.source_type,
            s.status,
            f"{s.confidence_score}%",
            s.deadline
        ])
    print(f"\n--- SCHOLARSHIP RECORDS (Showing {len(table_data)} of {len(schs)}) ---")
    print(tabulate(table_data, headers=["ID", "Scholarship Name", "Source Type", "Status", "Confidence", "Deadline"], tablefmt="grid"))


def list_changes(db: DatabaseManager):
    changes = db.get_change_history()
    if not changes:
        print("\nNo change history recorded yet. Run --demo to simulate Run 1 vs Run 2 changes.")
        return
    
    table_data = []
    for c in changes:
        table_data.append([
            c.scholarship_name[:25] + "..." if len(c.scholarship_name) > 25 else c.scholarship_name,
            c.field_name,
            c.old_value[:20] + "..." if len(c.old_value) > 20 else c.old_value,
            c.new_value[:20] + "..." if len(c.new_value) > 20 else c.new_value,
            c.detected_at[:19],
            c.evidence[:30] + "..." if len(c.evidence) > 30 else c.evidence
        ])
    print(f"\n--- CHANGE DETECTION AUDIT LOG ({len(changes)} Records) ---")
    print(tabulate(table_data, headers=["Scholarship", "Field Changed", "Old Value", "New Value", "Detected At", "Evidence Snippet"], tablefmt="grid"))


def main():
    parser = argparse.ArgumentParser(description="Scholarship Intelligence Crawler Runner")
    parser.add_argument("--run", action="store_true", help="Run full crawler across all sources")
    parser.add_argument("--demo", action="store_true", help="Run complete multi-run demonstration (Run 1 baseline + Run 2 changes/new discoveries)")
    parser.add_argument("--stats", action="store_true", help="Display intelligence metrics and status breakdowns")
    parser.add_argument("--list", action="store_true", help="List all scholarships currently stored in database")
    parser.add_argument("--changes", action="store_true", help="List change history audit trail")
    parser.add_argument("--export-json", type=str, help="Export scholarships database to specified JSON file path")
    parser.add_argument("--export-csv", type=str, help="Export scholarships database to specified CSV file path")

    args = parser.parse_args()
    print_banner()

    db = DatabaseManager()
    orchestrator = CrawlerOrchestrator(db)

    if args.demo:
        print("\n▶ Executing Multi-Run Crawler Demonstration...")
        orchestrator.simulate_multirun_changes()
        show_statistics(db)
        list_changes(db)
        list_scholarships(db)
    elif args.run:
        print("\n▶ Executing Full Crawler Pipeline...")
        orchestrator.run_full_crawl(live_network=True)
        show_statistics(db)
    elif args.changes:
        list_changes(db)
    elif args.list:
        list_scholarships(db)
    elif args.export_json:
        json_data = db.export_to_json()
        with open(args.export_json, "w") as f:
            f.write(json_data)
        print(f"Exported {len(json.loads(json_data))} records to {args.export_json}")
    elif args.export_csv:
        csv_data = db.export_to_csv()
        with open(args.export_csv, "w") as f:
            f.write(csv_data)
        print(f"Exported records to CSV at {args.export_csv}")
    else:
        # Default action: if database is empty, run baseline; otherwise display stats
        metrics = db.get_metrics()
        if metrics["total_discovered"] == 0:
            print("Initial database empty. Running initial crawl...")
            orchestrator.simulate_multirun_changes()
        show_statistics(db)
        print("\nCommands:")
        print("  python run_crawler.py --demo         # Run full multi-run change-detection demo")
        print("  python run_crawler.py --run          # Run live crawl")
        print("  python run_crawler.py --list         # List scholarship records")
        print("  python run_crawler.py --changes      # View change history audit trail")
        print("  streamlit run app.py                 # Launch interactive UI Dashboard")


if __name__ == "__main__":
    main()
