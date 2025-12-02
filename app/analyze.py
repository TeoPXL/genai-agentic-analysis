import sys
import argparse
import json
import os
from agents import Orchestrator

def print_report(results):
    print("\n" + "="*60)
    print("ANALYSIS REPORT")
    print("="*60 + "\n")

    print(f"Detected Stack: {', '.join(results.get('stack', []))}\n")

    findings_count = 0
    for report in results.get("expert_reports", []):
        role = report.get("role", "Unknown Expert")
        
        # Handle case where expert failed
        if "error" in report:
            print(f"[ERROR] Expert {role} failed: {report['error']}")
            print("-" * 40)
            continue

        for finding in report.get("findings", []):
            findings_count += 1
            severity = finding.get("severity", "Unknown")
            issue = finding.get("issue", "No description")
            # Try to get file from finding, fallback to report level, fallback to Unknown
            file_path = finding.get("file") or report.get("file") or "Unknown file"
            line = finding.get("line", "N/A")
            suggestion = finding.get("suggestion", "")

            print(f"[{severity.upper()}] {issue}")
            print(f"  Location: {file_path}:{line}")
            print(f"  Expert: {role}")
            if suggestion:
                print(f"  Suggestion: {suggestion}")
            print("-" * 40)

    if findings_count == 0:
        print("No significant issues found.")
    else:
        print(f"\nTotal Issues Found: {findings_count}")
    print("="*60)

def main():
    parser = argparse.ArgumentParser(description="GenAI Agentic Analysis CLI")
    parser.add_argument("path", nargs="?", help="Path to the file or directory to analyze. If not provided, reads from stdin.")
    parser.add_argument("--json", action="store_true", help="Output results as JSON.")
    args = parser.parse_args()

    orchestrator = Orchestrator()
    results = {}

    if args.path:
        if os.path.isdir(args.path):
            # Project Analysis
            results = orchestrator.run_project_analysis(args.path)
        elif os.path.isfile(args.path):
            # Single File Analysis
            try:
                with open(args.path, "r") as f:
                    content = f.read()
                results = orchestrator.run_analysis(content)
            except Exception as e:
                print(f"Error reading file: {e}", file=sys.stderr)
                sys.exit(1)
        else:
            print(f"Error: Path '{args.path}' not found.", file=sys.stderr)
            sys.exit(1)
    else:
        # Stdin Analysis
        if not sys.stdin.isatty():
            content = sys.stdin.read()
            if not content.strip():
                print("Error: Empty input.", file=sys.stderr)
                sys.exit(1)
            results = orchestrator.run_analysis(content)
        else:
            print("Error: No input provided. Please provide a file/directory path or pipe content via stdin.", file=sys.stderr)
            parser.print_help()
            sys.exit(1)

    if args.json:
        print(json.dumps(results, indent=2))
    else:
        print_report(results)

if __name__ == "__main__":
    main()
