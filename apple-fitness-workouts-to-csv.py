import xml.etree.ElementTree as ET
import csv
from datetime import datetime
import argparse
import sys


def parse_datetime(dt_str):
    """
    Parse datetime strings from Apple Health export, e.g.:
    '2024-01-01 07:03:21 -0500'
    """
    # Apple typically uses this format
    fmt = "%Y-%m-%d %H:%M:%S %z"
    try:
        return datetime.strptime(dt_str, fmt)
    except Exception as e:
        print(f"Warning: could not parse datetime '{dt_str}': {e}", file=sys.stderr)
        return None


def extract_workouts(xml_path, csv_path, start_date=None, end_date=None):
    print(f"Reading XML from: {xml_path}")
    tree = ET.parse(xml_path)
    root = tree.getroot()

    if start_date:
        print(f"Filtering workouts from: {start_date}")
    if end_date:
        print(f"Filtering workouts until: {end_date}")

    print(f"Writing CSV to: {csv_path}")
    with open(csv_path, "w", newline="", encoding="utf-8") as f_out:
        writer = csv.writer(f_out)

        # Header row – you can remove columns you don't care about
        writer.writerow([
            "date",
            "start_time",
            "end_time",
            "duration_minutes",
            "workout_type",
            "duration_raw",
            "duration_unit",
            "total_energy_burned",
            "total_energy_burned_unit",
            "total_distance",
            "total_distance_unit",
            "source_name",
        ])

        count = 0
        for workout in root.findall("Workout"):
            attrs = workout.attrib

            start_str = attrs.get("startDate")
            end_str = attrs.get("endDate")
            if not start_str or not end_str:
                continue

            start_dt = parse_datetime(start_str)
            end_dt = parse_datetime(end_str)
            if not start_dt or not end_dt:
                continue

            # Filter by date range if provided
            workout_date = start_dt.date()
            if start_date and workout_date < start_date:
                continue
            if end_date and workout_date > end_date:
                continue

            # Compute duration in minutes from timestamps
            duration_minutes = (end_dt - start_dt).total_seconds() / 60.0

            raw_duration = attrs.get("duration")  # Apple’s own duration value
            duration_unit = attrs.get("durationUnit")

            # Workout type, e.g. "HKWorkoutActivityTypeRunning" -> "Running"
            workout_type_raw = attrs.get("workoutActivityType", "")
            workout_type = workout_type_raw.replace("HKWorkoutActivityType", "").strip()

            total_energy = attrs.get("totalEnergyBurned")
            total_energy_unit = attrs.get("totalEnergyBurnedUnit")
            total_distance = attrs.get("totalDistance")
            total_distance_unit = attrs.get("totalDistanceUnit")
            source_name = attrs.get("sourceName")

            writer.writerow([
                start_dt.date().isoformat(),
                start_dt.strftime("%H:%M:%S"),
                end_dt.strftime("%H:%M:%S"),
                f"{duration_minutes:.1f}",
                workout_type,
                raw_duration,
                duration_unit,
                total_energy,
                total_energy_unit,
                total_distance,
                total_distance_unit,
                source_name,
            ])

            count += 1

    print(f"Done. Wrote {count} workouts.")


def main():
    parser = argparse.ArgumentParser(
        description="Extract Apple Health workouts from export.xml to a CSV summary."
    )
    parser.add_argument(
        "xml_path",
        help="Path to Apple Health export.xml file (from the ZIP).",
    )
    parser.add_argument(
        "csv_path",
        nargs="?",
        default="workouts_summary.csv",
        help="Output CSV path (default: workouts_summary.csv)",
    )
    parser.add_argument(
        "--start-date",
        type=str,
        help="Start date for filtering workouts (format: YYYY-MM-DD). Inclusive.",
    )
    parser.add_argument(
        "--end-date",
        type=str,
        help="End date for filtering workouts (format: YYYY-MM-DD). Inclusive.",
    )

    args = parser.parse_args()

    # Parse date strings to date objects
    start_date = None
    end_date = None
    if args.start_date:
        try:
            start_date = datetime.strptime(args.start_date, "%Y-%m-%d").date()
        except ValueError:
            print(f"Error: Invalid start date format '{args.start_date}'. Use YYYY-MM-DD.", file=sys.stderr)
            sys.exit(1)
    if args.end_date:
        try:
            end_date = datetime.strptime(args.end_date, "%Y-%m-%d").date()
        except ValueError:
            print(f"Error: Invalid end date format '{args.end_date}'. Use YYYY-MM-DD.", file=sys.stderr)
            sys.exit(1)

    # Validate date range
    if start_date and end_date and start_date > end_date:
        print("Error: Start date must be before or equal to end date.", file=sys.stderr)
        sys.exit(1)

    extract_workouts(args.xml_path, args.csv_path, start_date, end_date)


if __name__ == "__main__":
    main()