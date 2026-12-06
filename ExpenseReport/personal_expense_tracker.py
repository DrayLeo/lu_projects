# ========================================================================
# Program: Personal Expense Tracker
# Course: Programming Fundamentals - Week 4
# Author: Andray Yagvalk
# Date: December 4, 2026
# Level attempted: Base and Intermediate (first stage)
#
# Description: A menu-driven application for creating and loading expense
# reports. Expense categories are loaded from a JSON configuration file,
# and completed expense reports are stored as CSV files.
# ========================================================================

import os
import datetime
import csv
import json
import math
from pathlib import Path

BASE_DIRECTORY = Path(__file__).resolve().parent
CONFIG_DIRECTORY = BASE_DIRECTORY / "config"
FIELDS = ["Date", "Description", "Amount", "Category"]


# Build an expense record ready for csv.writer().
def build_record(description, amount, category):
    return [str(datetime.date.today()), description.strip()[:30],
            f"{amount:.2f}", category]


# Load the records from a CSV report and check its structure.
def load_records(filename):
    records = []
    if not os.path.exists(filename):
        return records

    try:
        with open(filename, "r", encoding="utf-8-sig", newline="") as file:
            reader = csv.reader(file, strict=True)
            if next(reader, None) != FIELDS:
                raise ValueError("Invalid expense report header.")

            for row in reader:
                if not row or not any(field.strip() for field in row):
                    continue
                if len(row) != 4:
                    raise ValueError("An expense record must contain four fields.")

                date, description, amount, category = row
                if datetime.date.fromisoformat(date).isoformat() != date:
                    raise ValueError("Invalid expense date.")
                if not description.strip() or len(description) > 30:
                    raise ValueError("Invalid expense description.")
                if not math.isfinite(float(amount)):
                    raise ValueError("Invalid expense amount.")
                if not category.strip():
                    raise ValueError("Invalid expense category.")
                records.append(row)
    except FileNotFoundError:
        return []

    return records


# Save a new report using the CSV header and one row per expense.
def save_records(filename, records, append=False):
    if append:
        with open(filename, "r+", encoding="utf-8", newline="") as file:
            existing = file.read()
            if existing and not existing.endswith(("\n", "\r")):
                file.write("\r\n")
            csv.writer(file).writerows(records)
        return

    if os.path.exists(filename):
        raise FileExistsError("An expense report with that name already exists.")
    with open(filename, "a", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(FIELDS)
        for record in records:
            writer.writerow(record)


# Display records in an aligned table.
def display_records(records):
    if not records:
        print("No expenses on record yet.")
        return

    amount_width = 12
    for record in records:
        amount_width = max(amount_width, len(f"${float(record[2]):.2f}"))

    print(f"{'Date':<12} {'Description':<30} {'Amount':>{amount_width}}  Category")
    print("-" * (12 + 1 + 30 + 1 + amount_width + 2 + 15))
    for date, description, amount, category in records:
        formatted_amount = f"${float(amount):.2f}"
        print(f"{date:<12} {description:<30} {formatted_amount:>{amount_width}}  {category}")


# Find records whose description or category contains the keyword.
def search_expenses(records, keyword):
    keyword = keyword.lower()
    matches = []
    for record in records:
        if keyword in record[1].lower() or keyword in record[3].lower():
            matches.append(record)
    return matches


# Add spending by category and put the highest total first.
def calculate_totals(records):
    totals = []

    for _, _, amount, category in records:
        amount = float(amount)
        for index, (name, total) in enumerate(totals):
            if name == category:
                totals[index] = (name, total + amount)
                break
        else:
            totals.append((category, amount))

    totals.sort(key=lambda entry: entry[1], reverse=True)
    return totals


# Select records whose stored date matches the given year and month.
def filter_by_month(records, year, month):
    matches = []
    for record in records:
        date_string = record[0]
        if date_string[:4] == year and date_string[5:7] == month:
            matches.append(record)
    return matches


# Write a spending summary and return the number of lines written.
def generate_report(records, filename, *, display=False):
    today = datetime.date.today()
    year, month = f"{today.year:04d}", f"{today.month:02d}"
    totals = calculate_totals(records)
    monthly_records = filter_by_month(records, year, month)
    total_spending = sum(total for _, total in totals)
    monthly_spending = sum(float(record[2]) for record in monthly_records)
    separator = "=" * 35
    lines = [
        separator,
        f"{'EXPENSE SUMMARY REPORT':^35}".rstrip(),
        f"Generated: {today}",
        separator,
        f"{'Total records:':<22}{len(records):>13}",
        f"{'Total spending:':<22}{f'${total_spending:.2f}':>13}",
        "",
        "--- Spending by Category ---",
    ]
    for category, total in totals:
        lines.append(f"{category:<22}{f'${total:.2f}':>13}")
    lines.extend([
        "",
        f"--- This Month ({year}-{month}) ---",
        f"{'Records this month:':<22}{len(monthly_records):>13}",
        f"{'Spending this month:':<22}{f'${monthly_spending:.2f}':>13}",
        separator,
    ])
    report = "\n".join(lines)
    if display:
        print(report, flush=True)

    line_count = 0
    with open(filename, "w", encoding="utf-8") as file:
        for line in report.splitlines():
            file.write(line + "\n")
            line_count += 1
    return line_count


class ExpenseTracker:

    def __init__(self):
        self.categories = self.load_expense_categories()
        self.active_report_path = None
        self.active_records = []

    def clear_screen(self):
        if os.isatty(1):
            os.system("cls" if os.name == "nt" else "clear")

    def show_header(self, report_open=False):
        print("\n---[PERSONAL EXPENSE TRACKER]-------------------------------------------")
        commands = "Help | Home | Exit"
        if report_open:
            commands = "Help | Home | View | Exit | Append | Search | Group | MthFlt | Genrpt"
        print(f"Commands: {commands}")
        print("------------------------------------------------------------------------")

    def help(self):
        path = CONFIG_DIRECTORY / "expense_tool.json"
        try:
            with open(path, "r", encoding="utf-8") as file:
                tools = json.load(file)
            print("\nHELP - APPLICATION TOOLS")
            for tool in tools:
                print(f"\n{tool['command']} - {tool['description']}")
                print(f"How to use: {tool['usage']}")
        except (OSError, ValueError, KeyError, TypeError) as error:
            print(f"File failed to load: {path} ({error})")

    def prompt(self, message):
        while True:
            answer = input(message).strip()
            command = answer.lower()

            if command == "home":
                self.clear_screen()
                return None
            elif command == "exit":
                raise SystemExit(0)
            elif command == "help":
                self.help()
            else:
                return answer

    def load_expense_categories(self):
        path = CONFIG_DIRECTORY / "Expense_catagory_list.json"
        with open(path, "r", encoding="utf-8") as file:
            items = json.load(file)

        if not isinstance(items, list) or not items:
            raise ValueError("The expense category list must not be empty.")

        categories = []
        for item in items:
            name = item["name"].strip()
            if not name or name.lower() in [entry.lower() for entry in categories]:
                raise ValueError("Expense category names must be nonempty and unique.")
            categories.append(name)

        return tuple(categories)

    def open_report(self, path, records):
        self.active_report_path = path
        self.active_records = records

        self.view_report()

        while True:
            answer = self.prompt("\nEnter command: ")
            if answer is None:
                return
            if answer.lower() == "search":
                if not self.search_report():
                    return
            elif answer.lower() == "group":
                self.show_category_totals()
            elif answer.lower() == "mthflt":
                self.show_current_month()
            elif answer.lower() == "genrpt":
                filename = BASE_DIRECTORY / "expense_report.txt"
                line_count = generate_report(self.active_records, filename, display=True)
                print(f"Report saved to {filename.name} ({line_count} lines written).")
            elif answer.lower() == "view":
                self.view_report()
            elif answer.lower() == "append":
                if not self.append_report():
                    return
            else:
                print("Enter Help, Home, View, Exit, Append, Search, Group, MthFlt, or Genrpt.")

    def view_report(self):
        self.clear_screen()
        self.show_header(report_open=True)
        print(f"\nActive Report: {self.active_report_path.name}")
        print("\n===== Expense Records =====")
        display_records(self.active_records)

    def append_report(self):
        records = self.collect_expenses()
        if records is None:
            return False
        if records:
            save_records(self.active_report_path, records, append=True)
            self.active_records.extend(records)
            print(f"Added {len(records)} expense(s) to {self.active_report_path.name}.")
        return True

    def show_current_month(self):
        today = datetime.date.today()
        records = filter_by_month(self.active_records, f"{today.year:04d}", f"{today.month:02d}")
        print("\n===== Expenses This Month =====")
        if records:
            display_records(records)
        else:
            print("No expenses recorded this month.")

    def show_category_totals(self):
        totals = calculate_totals(self.active_records)
        print("\n===== Spending by Category =====")
        if totals:
            category_width = max(20, max(len(category) for category, _ in totals))
            amount_width = max(len(f"{total:.2f}") for _, total in totals)
            for category, total in totals:
                print(f"{category:<{category_width}}  ${total:>{amount_width}.2f}")
        else:
            print("No expenses on record yet.")
        print("================================")

    def search_report(self):
        while True:
            keyword = self.prompt("Enter a keyword: ")
            if keyword is None:
                return False
            if keyword:
                break
            print("Enter a nonempty keyword.")

        matches = search_expenses(self.active_records, keyword)
        if matches:
            print("\n===== Search Results =====")
            display_records(matches)
        else:
            print("No expenses matched your keyword.")
        return True

    def prompt_number(self, message):
        while True:
            answer = self.prompt(message)
            if answer is None:
                return None
            try:
                number = int(answer)
                if number < 0:
                    raise ValueError
                return number
            except ValueError:
                print("Enter a nonnegative whole number.")

    def prompt_description(self):
        while True:
            description = self.prompt("Description: ")
            if description is None:
                return None
            if description:
                return description
            print("Enter a description.")

    def prompt_amount(self):
        while True:
            answer = self.prompt("Amount: ")
            if answer is None:
                return None
            try:
                amount = float(answer)
                if not math.isfinite(amount):
                    raise ValueError
                return amount
            except ValueError:
                print("Invalid amount. Please enter a numeric value.")

    def select_category(self):
        print("\nAVAILABLE EXPENSE CATEGORIES")
        print(f"{'Index':<6} | Category")
        print("-" * 35)
        for index, category in enumerate(self.categories, 1):
            print(f"{index:<6} | {category}")

        while True:
            choice = self.prompt("Category index: ")
            if choice is None:
                return None
            if choice.isdecimal() and 1 <= int(choice) <= len(self.categories):
                return self.categories[int(choice) - 1]
            print("Enter a displayed category index.")

    def valid_report_name(self, name):
        if not name or name in (".", "..") or name.endswith((".", " ")):
            return False
        for character in name:
            if character in '<>:"/\\|?*' or ord(character) < 32:
                return False
        base_name = name.split(".")[0].upper()
        if base_name in ("CON", "PRN", "AUX", "NUL"):
            return False
        for number in range(1, 10):
            if base_name in (f"COM{number}", f"LPT{number}"):
                return False
        return True

    def collect_expenses(self):
        count = self.prompt_number("How many expenses do you want to add? ")
        if count is None:
            return

        records = []
        for index in range(1, count + 1):
            print(f"\n--- Expense {index} ---")
            description = self.prompt_description()
            if description is None:
                return
            amount = self.prompt_amount()
            if amount is None:
                return
            category = self.select_category()
            if category is None:
                return
            records.append(build_record(description, amount, category))
            print(f"Selected category: {category}")
        return records

    def new_report(self):
        print("\nCREATE NEW EXPENSE REPORT")
        records = self.collect_expenses()
        if records is None:
            return

        self.clear_screen()
        print("\n===== Updated Expense Records =====")
        display_records(records)

        while True:
            name = self.prompt("\nEnter a name to save the expense report: ")
            if name is None:
                return
            if name.lower().endswith(".csv"):
                name = name[:-4]
            if not self.valid_report_name(name):
                print("Enter a valid report name.")
                continue

            path = BASE_DIRECTORY / f"{name}.csv"
            if any(existing.name.lower() == path.name.lower()
                   for existing in BASE_DIRECTORY.iterdir()):
                print("That expense report already exists. Enter another name.")
                continue

            save_records(path, records)
            self.open_report(path, records)
            return

    def load_report(self):
        self.clear_screen()
        reports = []
        # Only CSV files with the required header and valid records are listed.
        for path in sorted(BASE_DIRECTORY.iterdir(), key=lambda item: item.name.lower()):
            if path.is_file() and path.suffix.lower() == ".csv":
                try:
                    load_records(path)
                    if os.path.exists(path):
                        reports.append(path)
                except (OSError, ValueError, csv.Error):
                    continue

        if not reports:
            print("\nNo expense report was found in the root directory.")
            while True:
                answer = self.prompt("Would you like to create a NEW Expense Report? y=Yes / n=No: ")
                if answer is None or answer.lower() == "n":
                    return
                if answer.lower() == "y":
                    self.new_report()
                    return
                print("Enter y or n.")

        print("\nSAVED EXPENSE REPORTS")
        print(f"{'Index':<6} | Expense Report")
        print("-" * 45)
        for index, path in enumerate(reports, 1):
            print(f"{index:<6} | {path.name}")

        while True:
            choice = self.prompt("Expense report index: ")
            if choice is None:
                return
            if choice.isdecimal() and 1 <= int(choice) <= len(reports):
                path = reports[int(choice) - 1]
                break
            print("Enter a displayed expense report index.")

        if not os.path.exists(path):
            print("The selected expense report no longer exists.")
            return
        records = load_records(path)
        self.open_report(path, records)

    def run(self):
        print("\nWelcome to the Personal Expense Tracker!")
        while True:
            self.show_header()
            print("1 - Create New Expense Report")
            print("2 - Load Existing Expense Report")
            choice = self.prompt("\nSelect an option: ")
            if choice is None:
                continue
            if choice == "1":
                self.new_report()
            elif choice == "2":
                self.load_report()
            else:
                print("Choose an available menu option, or enter a displayed command.")


# Run the application only when this file is executed directly.
if __name__ == "__main__":
    try:
        ExpenseTracker().run()
    except (EOFError, KeyboardInterrupt):
        print("\nUnfinished expense entries have not been saved.")
    except FileNotFoundError as error:
        print(f"Required file not found: {error}")
    except ValueError as error:
        print(f"Invalid value: {error}")
    except Exception as error:
        print(f"Unable to continue: {error}")
    finally:
        print("Thank you for using Expense Tracker. Goodbye!")
