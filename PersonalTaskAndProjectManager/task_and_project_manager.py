# Student: Andray Yagvalk
# Level attempted: Basic and Intermediate

"""SQLite-backed personal task manager."""

import sqlite3
import os
import csv
import json
from datetime import date
from pathlib import Path

CONFIG_DIRECTORY = Path(__file__).resolve().parent / "config"


class TaskManager:
    """Manage projects and tasks in a SQLite database."""

    def __init__(self, db_file):
        self.conn = None
        try:
            self.conn = sqlite3.connect(db_file)
            self.conn.execute("PRAGMA foreign_keys = ON")
            self._setup_tables()
        except sqlite3.Error:
            if self.conn is not None:
                self.conn.close()
            raise

    def _setup_tables(self):
        cursor = self.conn.cursor()
        cursor.execute("""CREATE TABLE IF NOT EXISTS projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
            description TEXT, status TEXT DEFAULT 'Active', due_date TEXT)""")
        cursor.execute("""CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL,
            description TEXT, priority TEXT DEFAULT 'Medium',
            status TEXT DEFAULT 'Pending', due_date TEXT,
            project_id INTEGER REFERENCES projects(id))""")
        self.conn.commit()

    def add_project(self, name, description, due_date):
        cursor = self.conn.execute(
            "INSERT INTO projects (name, description, due_date) VALUES (?, ?, ?)",
            (name, description, due_date))
        self.conn.commit()
        return cursor.lastrowid

    def get_all_projects(self):
        return self.conn.execute("SELECT * FROM projects ORDER BY name").fetchall()

    def add_task(self, title, description, priority, due_date, project_id=None):
        try:
            # This check also protects databases created before foreign keys were added.
            if project_id is not None and not self.conn.execute(
                "SELECT 1 FROM projects WHERE id = ?", (project_id,)
            ).fetchone():
                print("Project ID not found.")
                return None
            cursor = self.conn.execute(
                "INSERT INTO tasks (title, description, priority, due_date, project_id) VALUES (?, ?, ?, ?, ?)",
                (title, description, priority, due_date, project_id))
            self.conn.commit()
            return cursor.lastrowid
        except sqlite3.Error as error:
            self.conn.rollback()
            print(f"Could not add task: {error}")
            return None

    def get_all_tasks(self):
        try:
            return self.conn.execute("SELECT * FROM tasks ORDER BY priority, due_date").fetchall()
        except sqlite3.Error as error:
            print(f"Could not retrieve tasks: {error}")
            return []

    def get_tasks_by_status(self, status):
        try:
            return self.conn.execute("SELECT * FROM tasks WHERE status = ? ORDER BY priority", (status,)).fetchall()
        except sqlite3.Error as error:
            print(f"Could not retrieve tasks: {error}")
            return []

    def update_task_status(self, task_id, new_status):
        try:
            cursor = self.conn.execute("UPDATE tasks SET status = ? WHERE id = ?", (new_status, task_id))
            self.conn.commit()
            return cursor.rowcount > 0
        except sqlite3.Error as error:
            self.conn.rollback()
            print(f"Could not update task: {error}")
            return False

    def delete_task(self, task_id):
        try:
            cursor = self.conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
            self.conn.commit()
            return cursor.rowcount > 0
        except sqlite3.Error as error:
            self.conn.rollback()
            print(f"Could not delete task: {error}")
            return False

    def get_project_tasks(self, project_id):
        return self.conn.execute("SELECT * FROM tasks WHERE project_id = ? ORDER BY priority, due_date", (project_id,)).fetchall()

    def get_tasks_with_project_name(self):
        return self.conn.execute("""SELECT t.id, t.title, t.priority, t.status, t.due_date, p.name
            FROM tasks t LEFT JOIN projects p ON t.project_id = p.id
            ORDER BY t.priority, t.due_date""").fetchall()

    def get_project_summary(self, project_id):
        return self.conn.execute("SELECT status, COUNT(*) FROM tasks WHERE project_id = ? GROUP BY status", (project_id,)).fetchall()

    def search_tasks(self, keyword):
        pattern = '%' + keyword + '%'
        return self.conn.execute("SELECT * FROM tasks WHERE title LIKE ? OR description LIKE ?", (pattern, pattern)).fetchall()

    def export_to_csv(self, filename):
        try:
            rows = self.get_tasks_with_project_name()
            with open(filename, 'w', newline='', encoding='utf-8') as file:
                writer = csv.writer(file)
                writer.writerow(['ID', 'Title', 'Priority', 'Status', 'Due Date', 'Project'])
                for row in rows:
                    writer.writerow((*row[:-1], row[-1] if row[-1] is not None else '(No Project)'))
            return len(rows)
        except (IOError, sqlite3.Error) as error:
            print(f"Could not export tasks: {error}")
            return None

    def close(self):
        self.conn.close()


def display_tasks(tasks):
    """Print task query results in an aligned, readable table."""
    if not tasks:
        print("No tasks found.")
        return

    print(f"{'ID':<5} {'Title':<25} {'Priority':<12} {'Status':<15} {'Due Date':<10}")
    print("-" * 73)
    for task_id, title, _description, priority, status, due_date, _project_id in tasks:
        short_title = title[:25]
        print(
            f"{task_id:<5} {short_title:<25} {priority:<12} "
            f"{status:<15} {due_date or '':<10}"
        )


def clear_screen():
    """Clear the terminal when running interactively."""
    if os.isatty(1):
        os.system("cls" if os.name == "nt" else "clear")


def main_display_interface(conn, clear=True, order_by_id=False):
    """Show the tracker header and current database tasks."""
    if clear:
        clear_screen()
    print("---[Personal Task and Project Tracker]------------------------------------------")
    print("Commands: Help | Instr | Home | Exit")
    print("Task Tools:     AddTask | AllTasks | ByStat | ChStat | DelT")
    print("Project Tools:  Addpro  | AllPros  | ByPro  | ProSum | Search | Export")
    print("--------------------------------------------------------------------------------")
    tasks = conn.get_all_tasks()
    if order_by_id:
        tasks.sort(key=lambda task: task[0])
    display_tasks(tasks)
    return tasks

def prompt_add_task(conn):
    """Collect task details and add the task to the database."""
    while True:
        title = input("Title: ").strip()
        if title:
            break
        print("A title is required.")
    description = input("Description (optional): ").strip()
    while True:
        priority_input = input("Priority (H-(High), M-(Medium), L-(Low)) [M]: ").strip().lower() or "m"
        priority = {"h": "High", "m": "Medium", "l": "Low",
                    "high": "High", "medium": "Medium", "low": "Low"}.get(priority_input)
        if priority is not None:
            break
        print("Priority must be H, M, or L.")
    while True:
        due_date = input("Due date (YYYY-MM-DD, optional): ").strip()
        if not due_date:
            break
        try:
            if date.fromisoformat(due_date).isoformat() != due_date:
                raise ValueError
            break
        except ValueError:
            print("Enter a valid due date in YYYY-MM-DD format.")
    projects = conn.get_all_projects()
    display_projects(projects)
    project_ids = {project[0] for project in projects}
    while True:
        choice = input("Project ID (press Enter for no project): ").strip()
        if not choice:
            project_id = None
            break
        if choice.isascii() and choice.isdigit() and int(choice) in project_ids:
            project_id = int(choice)
            break
        print("Enter a project ID from the list, or press Enter for no project.")
    task_id = conn.add_task(title, description, priority, due_date or None, project_id)
    if task_id is not None:
        main_display_interface(conn)
        print(f"Task added (ID: {task_id}).")


def prompt_change_status(conn):
    """Select a task by ID and update its status."""
    tasks = main_display_interface(conn, order_by_id=True)
    if not tasks:
        return
    tasks_by_id = {task[0]: task for task in tasks}
    while True:
        task_id_input = input("Task ID to change: ").strip()
        try:
            task_id = int(task_id_input)
        except ValueError:
            print("Enter a valid task ID.")
            continue
        if task_id in tasks_by_id:
            break
        print("Task ID not found. Enter an ID from the list.")
    print(f"Current status: {tasks_by_id[task_id][4]}")
    statuses = {"p": "Pending", "g": "In Progress", "d": "Done"}
    while True:
        choice = input("New status (P-Pending, G-In Progress, D-Done): ").strip().lower()
        if choice in statuses:
            break
        print("Enter P, G, or D.")
    if conn.update_task_status(task_id, statuses[choice]):
        main_display_interface(conn, order_by_id=True)
        print(f"Status updated for task {task_id}.")
    else:
        print("Status could not be updated; the task may no longer exist.")


def prompt_delete_task(conn):
    """Select a task by ID and delete it."""
    tasks = main_display_interface(conn, order_by_id=True)
    if not tasks:
        return
    task_ids = {task[0] for task in tasks}
    while True:
        try:
            task_id = int(input("Task ID to delete: ").strip())
        except ValueError:
            print("Enter a valid task ID.")
            continue
        if task_id in task_ids:
            break
        print("Task ID not found. Enter an ID from the list.")
    if conn.delete_task(task_id):
        main_display_interface(conn, order_by_id=True)
        print(f"Task {task_id} deleted.")
    else:
        print("Task could not be deleted; it may no longer exist.")


def display_projects(projects):
    """Show projects in ID order."""
    if not projects:
        print("No projects found.")
        return
    print(f"{'ID':<5} {'Name':<25} {'Status':<12} {'Due Date':<10} Description")
    print("-" * 80)
    for project_id, name, description, status, due_date in sorted(projects):
        print(f"{project_id:<5} {name[:25]:<25} {status or '':<12} {due_date or '':<10} {description or ''}")


def project_tools(conn, tool):
    """Perform the selected project tool."""
    if tool == "addpro":
        while True:
            name = input("Project name: ").strip()
            if name:
                break
            print("A project name is required.")
        description = input("Description (optional): ").strip()
        while True:
            due_date = input("Due date (YYYY-MM-DD, optional): ").strip()
            try:
                if due_date and date.fromisoformat(due_date).isoformat() != due_date:
                    raise ValueError
                break
            except ValueError:
                print("Enter a valid due date in YYYY-MM-DD format.")
        project_id = conn.add_project(name, description, due_date or None)
        print(f"Project added (ID: {project_id}).")
    elif tool == "allpros":
        display_projects(conn.get_all_projects())
    elif tool in ("bypro", "prosum"):
        projects = conn.get_all_projects()
        display_projects(projects)
        if not projects:
            return
        ids = {project[0] for project in projects}
        while True:
            choice = input("Project ID: ").strip()
            if choice.isascii() and choice.isdigit() and int(choice) in ids:
                break
            print("Enter a project ID from the list.")
        if tool == "bypro":
            display_tasks(conn.get_project_tasks(int(choice)))
        else:
            summary = conn.get_project_summary(int(choice))
            if not summary:
                print("No tasks found for this project.")
            else:
                print(f"Task summary for project {choice}:")
                for status, count in summary:
                    print(f"{status}: {count}")


def show_help():
    """Display command descriptions from the configuration file."""
    path = CONFIG_DIRECTORY / "help.json"
    try:
        with path.open("r", encoding="utf-8") as file:
            tools = json.load(file)
        if not isinstance(tools, list):
            raise ValueError("Expected a list of commands")
        print("\nHELP - COMMANDS AND TOOLS")
        for tool in tools:
            print(f"\n{tool['command']} - {tool['description']}")
            print(f"How to use: {tool['usage']}")
    except (OSError, ValueError, TypeError, KeyError) as error:
        print(f"Could not load {path}: {error}")


def show_instructions():
    """Display the instructions stored in the configuration file."""
    path = CONFIG_DIRECTORY / "instruction.txt"
    try:
        print("\n" + path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError) as error:
        print(f"Could not load {path}: {error}")


def run_interface(conn):
    """Read commands until the user exits."""
    main_display_interface(conn, clear=False)
    while True:
        try:
            command = input("\nCommand: ").strip().lower()
            if command == "exit":
                break
            if command == "home":
                main_display_interface(conn)
            elif command == "addtask":
                prompt_add_task(conn)
            elif command == "alltasks":
                main_display_interface(conn)
            elif command == "chstat":
                prompt_change_status(conn)
            elif command == "del":
                prompt_delete_task(conn)
            elif command in ("addpro", "allpros", "bypro", "prosum"):
                project_tools(conn, command)
            elif command == "search":
                keyword = input("Search title or description: ").strip()
                display_tasks(conn.search_tasks(keyword))
            elif command == "export":
                filename = input("CSV filename: ").strip()
                if not filename:
                    print("A filename is required.")
                else:
                    count = conn.export_to_csv(filename)
                    if count is not None:
                        print(f"Exported {count} tasks to {filename}.")
            elif command == "bystat":
                statuses = {"p": "Pending", "g": "In Progress", "d": "Done"}
                while True:
                    choice = input("Status (P-Pending, G-In Progress, D-Done): ").strip().lower()
                    if choice in statuses:
                        break
                    print("Enter P, G, or D.")
                display_tasks(conn.get_tasks_by_status(statuses[choice]))
            elif command == "help":
                show_help()
            elif command == "instr":
                show_instructions()
            else:
                print("Unknown command. Enter Help for available commands.")
        except (EOFError, KeyboardInterrupt):
            print()
            break
        except (sqlite3.Error, OSError) as error:
            print(f"Operation failed: {error}")


if __name__ == "__main__":
    try:
        conn = TaskManager("tasks.db")
    except sqlite3.Error as error:
        print(f"Unable to initialize the database: {error}")
    else:
        try:
            clear_screen()
            print(
            "========================================= \n"+
            "DataBase Status: Connection Successfully. \n"+
            "========================================= \n"
            )
            run_interface(conn)
        except sqlite3.Error as error:
            print(f"Database operation failed: {error}")
        finally:
            conn.close()
