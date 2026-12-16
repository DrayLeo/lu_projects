"""Run the object-oriented Student Record Management System."""

import csv


def read_input(prompt):
    """Read a console response and strip surrounding whitespace."""
    return input(prompt).strip()


class Student:
    """Represent one student record from the CSV file."""

    def __init__(self, student_id, student_name, major, gpa, total_credits):
        """Store the five fields from one CSV record."""
        self.student_id = student_id
        self.student_name = student_name
        self.major = major
        self.gpa = gpa
        self.total_credits = total_credits

    def __str__(self):
        """Format the student's details for the search result."""
        return (
            f"  Student ID    : {self.student_id}\n"
            f"  Student Name  : {self.student_name}\n"
            f"  Major         : {self.major}\n"
            f"  GPA           : {self.gpa}\n"
            f"  Total Credits : {self.total_credits}"
        )


class GraduateStudent(Student):
    """Represent a student with an associated thesis topic."""

    def __init__(
        self, student_id, student_name, major, gpa, total_credits, thesis_topic
    ):
        """Store the student fields and the thesis topic."""
        super().__init__(student_id, student_name, major, gpa, total_credits)
        self.thesis_topic = thesis_topic

    def __str__(self):
        """Format the student details with the thesis topic appended."""
        return f"{super().__str__()}\n  Thesis Topic  : {self.thesis_topic}"


class StudentRoster:
    """Load, list, and search a collection of student records."""

    def __init__(self):
        """Start with an empty roster."""
        self.students = []
        self.csv_loaded = False
        self.csv_filename = ""
        self._students_by_id = []

    def load_csv(self, filename):
        """Replace the roster after the entire CSV has been read successfully."""
        fields = ("StudentID", "StudentName", "Major", "GPA", "TotalCredits")
        students = []

        try:
            with open(filename, encoding="utf-8-sig", newline="") as csv_file:
                reader = csv.DictReader(csv_file, strict=True)
                headers = reader.fieldnames or []
                if not set(fields).issubset(headers):
                    raise ValueError("Expected CSV columns: " + ", ".join(fields))
                if len(headers) != len(set(headers)):
                    raise ValueError("The CSV contains duplicate column names.")

                for row in reader:
                    if None in row or None in row.values():
                        raise ValueError(
                            f"Row ending on line {reader.line_num} has an "
                            "incorrect number of fields."
                        )
                    students.append(
                        Student(
                            row["StudentID"],
                            row["StudentName"],
                            row["Major"],
                            row["GPA"],
                            row["TotalCredits"],
                        )
                    )
        except FileNotFoundError:
            print(
                f"\nFile '{filename}' was not found. "
                "Check the filename and try again."
            )
            return
        except (OSError, UnicodeError) as error:
            print(f"\nCould not read '{filename}': {error}")
            return
        except (csv.Error, ValueError) as error:
            print(f"\nInvalid CSV in '{filename}': {error}")
            return

        # Keep CSV order for listing and sort a separate list for binary search.
        self._students_by_id = sorted(
            students, key=lambda student: student.student_id.strip().upper()
        )
        self.students = students
        self.csv_loaded = True
        self.csv_filename = filename
        print(
            f"\nSuccess! {len(self.students)} student record(s) loaded "
            f"from '{self.csv_filename}'."
        )

    def list_students(self):
        """Print the table in the same order as the source CSV."""
        if not self.csv_loaded:
            print(
                "\nNo data loaded. Please use Option 1 to read a CSV file first."
            )
            return

        print()
        print("-" * 82)
        print(
            f"{'#':<5} {'Student ID':<12} {'Student Name':<22} "
            f"{'Major':<24} {'GPA':<6} {'Credits'}"
        )
        print("-" * 82)
        for row_number, student in enumerate(self.students, start=1):
            print(
                f"{row_number:<5} "
                f"{student.student_id:<12} "
                f"{student.student_name:<22} "
                f"{student.major:<24} "
                f"{student.gpa:<6} "
                f"{student.total_credits}"
            )
        print("-" * 82)
        print(f"Total records: {len(self.students)}")

    def search_by_id(self, search_id):
        """Return the first matching student using binary search."""
        target_id = search_id.strip().upper()
        low = 0
        high = len(self._students_by_id)
        match = None

        while low < high:
            middle = (low + high) // 2
            student = self._students_by_id[middle]
            student_id = student.student_id.strip().upper()

            if student_id < target_id:
                low = middle + 1
            else:
                if student_id == target_id:
                    match = student
                # Search the left half for any earlier occurrence of this ID.
                high = middle

        return match

    def run(self):
        """Display the menu and pass user responses to the roster methods."""
        print("=" * 60)
        print("   Student Record Management System")
        print("=" * 60)

        while True:
            print()
            print("Please select an option:")
            print("  1. Read CSV")
            print("  2. List CSV Contents")
            print("  3. Search for Student by ID")
            print("  4. Exit")
            print()

            menu_choice = read_input("Enter your choice (1-4): ")

            if menu_choice == "1":
                filename = read_input("Enter the CSV filename (e.g., students.csv): ")
                self.load_csv(filename)
            elif menu_choice == "2":
                self.list_students()
            elif menu_choice == "3":
                if not self.csv_loaded:
                    print(
                        "\nNo data loaded. "
                        "Please use Option 1 to read a CSV file first."
                    )
                    continue

                search_id = read_input("Enter the Student ID to search for: ")
                student = self.search_by_id(search_id)
                print()
                if student is None:
                    print(f"No student found with ID '{search_id}'.")
                else:
                    print("Student found!")
                    print("-" * 40)
                    print(student)
                    print("-" * 40)
            elif menu_choice == "4":
                print()
                print(
                    "Thank you for using the Student Record Management System. "
                    "Goodbye!"
                )
                break
            else:
                print()
                print(
                    f"'{menu_choice}' is not a valid option. "
                    "Please enter 1, 2, 3, or 4."
                )


if __name__ == "__main__":
    StudentRoster().run()
