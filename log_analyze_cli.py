import argparse
import json
import sys
import csv
from datetime import datetime
from collections import Counter
from typing import Dict, Optional

def parse_log_line(line: str) -> Optional[Dict[str, str]]:
    """
    Attempts to parse a log line. Detects if it's JSON or plain text.
    """
    line = line.strip()
    if not line:
        return None

    try:
        data = json.loads(line)
        return {
            "timestamp": data.get("timestamp", "UNKNOWN"),
            "level": data.get("level", "UNKNOWN").upper(),
            "message": data.get("message", "")
        }
    except json.JSONDecodeError:
        pass

    parts = line.split(" ", 3)
    if len(parts) < 4:
        return None

    return {
        "timestamp": f"{parts[0]} {parts[1]}",
        "level": parts[2].upper(),
        "message": parts[3]
    }

def parse_time(time_str: str, format_str: str) -> Optional[datetime]:
    """Helper to safely convert string times to datetime objects."""
    try:
        return datetime.strptime(time_str, format_str)
    except ValueError:
        return None

def process_log_file(file_path: str, filter_level: str = None, start_time: str = None, end_time: str = None, export_path: str = None):
    level_counts = Counter()
    error_messages = Counter()
    error_timestamps = []
    total_logs = 0

    # Convert filter times to datetime objects once, outside the loop
    dt_start = parse_time(start_time, "%Y-%m-%d %H:%M") if start_time else None
    dt_end = parse_time(end_time, "%Y-%m-%d %H:%M") if end_time else None

    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            for line_number, line in enumerate(file, start=1):
                parsed_data = parse_log_line(line)
                
                if not parsed_data:
                    continue

                # --- FEATURE 5: Filtering ---
                if filter_level and parsed_data["level"] != filter_level.upper():
                    continue

                # Time filtering
                if dt_start or dt_end:
                    log_dt = parse_time(parsed_data["timestamp"], "%Y-%m-%d %H:%M:%S")
                    if log_dt:
                        if dt_start and log_dt < dt_start:
                            continue
                        if dt_end and log_dt > dt_end:
                            continue

                # --- TRACKING METRICS ---
                total_logs += 1
                level_counts[parsed_data["level"]] += 1

                # --- FEATURE 4: Track Errors ---
                if parsed_data["level"] == "ERROR":
                    error_messages[parsed_data["message"]] += 1
                    # Extract just the time part (HH:MM:SS) for clean output
                    time_only = parsed_data["timestamp"].split(" ")[1] if " " in parsed_data["timestamp"] else parsed_data["timestamp"]
                    error_timestamps.append(time_only)

    except FileNotFoundError:
        print(f"Error: The file '{file_path}' was not found.")
        sys.exit(1)

    # --- CALCULATE FINAL OUTPUTS ---
    most_common_err = error_messages.most_common(1)
    most_common_msg = most_common_err[0][0] if most_common_err else "None"

    print("\n--- Log Summary ---")
    print(f"Total logs:           {total_logs}")
    print(f"Errors:               {level_counts.get('ERROR', 0)}")
    print(f"Warnings:             {level_counts.get('WARNING', 0)}")
    print(f"Info:                 {level_counts.get('INFO', 0)}")
    print(f"Most frequent error:  \"{most_common_msg}\"")
    
    # Show up to first 5 error timestamps so we don't flood the terminal
    formatted_timestamps = ", ".join(error_timestamps[:5])
    if len(error_timestamps) > 5:
        formatted_timestamps += " ..."
    print(f"Failure timestamps:   {formatted_timestamps}")
    print("-------------------\n")

    # --- FEATURE 6: Export to CSV ---
    if export_path:
        try:
            with open(export_path, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.writer(csvfile)
                writer.writerow(["metric", "value"])
                writer.writerow(["total_logs", total_logs])
                writer.writerow(["errors", level_counts.get("ERROR", 0)])
                writer.writerow(["warnings", level_counts.get("WARNING", 0)])
                writer.writerow(["info", level_counts.get("INFO", 0)])
                writer.writerow(["most_common_error", most_common_msg])
            print(f"Summary successfully exported to {export_path}")
        except Exception as e:
            print(f"Failed to write CSV: {e}")

def main():
    parser = argparse.ArgumentParser(description="Analyze plain text and JSON log files.")
    parser.add_argument("-file", required=True, help="Path to the log file")
    
    # New arguments for Features 5 and 6
    parser.add_argument("--level", help="Filter by log level (e.g., ERROR)")
    parser.add_argument("--from", dest="start_time", help="Start time (YYYY-MM-DD HH:MM)")
    parser.add_argument("--to", dest="end_time", help="End time (YYYY-MM-DD HH:MM)")
    parser.add_argument("-export", dest="export_path", help="Path to export CSV summary")
    
    args = parser.parse_args()
    
    process_log_file(args.file, args.level, args.start_time, args.end_time, args.export_path)

if __name__ == "__main__":
    main()