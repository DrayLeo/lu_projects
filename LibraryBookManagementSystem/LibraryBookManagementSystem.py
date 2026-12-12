"""Interactive Library Book Management System."""

import json
import math
import os
from pathlib import Path
import tempfile


BASE_DIRECTORY = Path(__file__).resolve().parent
CONFIG_DIRECTORY = BASE_DIRECTORY / "config"


class Book:
    """A library book and its current lending status."""

    def __init__(self, title, author, isbn, year, genre):
        self.title = title
        self.author = author
        self.isbn = isbn
        self.year = year
        self.genre = genre
        self.available = True
        self.borrower = None

    def __str__(self):
        return (f"{self.isbn:<15}  {self.title:<30}  {self.author:<22}  "
                f"{self.year:>4}  {self.genre:<16}  {self.get_status()}")

    def check_out(self, patron_name):
        if not self.available:
            return False
        self.available = False
        self.borrower = patron_name
        return True

    def return_book(self):
        self.available = True
        self.borrower = None
        return f"'{self.title}' has been returned and is now available."

    def get_status(self):
        if self.available:
            return "Available"
        return "Checked-Out"


class EBook(Book):
    def __init__(self, title, author, isbn, year, genre, file_format, file_size_mb):
        super().__init__(title, author, isbn, year, genre)
        self.file_format = file_format
        self.file_size_mb = file_size_mb
        self.active_downloads = 0

    def check_out(self, patron_name):
        self.active_downloads += 1
        return True

    def get_status(self):
        if not self.active_downloads:
            return "Digital — available for download"
        return f"Digital — {self.active_downloads} active download(s)"

    def __str__(self):
        return super().__str__() + f"\n  [Format: {self.file_format} | {self.file_size_mb} MB]"

    def get_download_info(self):
        return f"Format: {self.file_format} | Size: {self.file_size_mb} MB | Downloads: {self.active_downloads}"


class AudioBook(Book):
    def __init__(self, title, author, isbn, year, genre, narrator, duration_hours):
        super().__init__(title, author, isbn, year, genre)
        self.narrator = narrator
        self.duration_hours = duration_hours

    def __str__(self):
        return super().__str__() + f"\n  [Narrator: {self.narrator} | Duration: {self.duration_hours} hrs]"

    def get_listening_info(self):
        info = f"Narrated by {self.narrator}. Listening time: {self.duration_hours} hours."
        if self.duration_hours > 10:
            info += " (Long listen — plan accordingly!)"
        return info


class ReferenceBook(Book):
    def __init__(self, title, author, isbn, year, genre, edition):
        super().__init__(title, author, isbn, year, genre)
        self.edition = edition
        self.available = False

    def check_out(self, patron_name):
        print("Reference books are for in-library use only and cannot be checked out.")
        return False

    def return_book(self):
        return "Reference books do not need to be returned."

    def get_status(self):
        return f"In-Library Use Only (Edition {self.edition})"

    def __str__(self):
        return super().__str__() + f"\n  [Reference — Edition {self.edition} — In-Library Use Only]"

    def get_reference_info(self):
        return f"Edition {self.edition}; for in-library use only."


class Library:
    """Manage a named collection of books and its JSON representation."""

    def __init__(self, name):
        self.name = name
        self.collection = []

    def add_book(self, book):
        self.collection.append(book)

    def find_by_isbn(self, isbn):
        return next((book for book in self.collection if book.isbn == isbn), None)

    def remove_book(self, isbn):
        book = self.find_by_isbn(isbn)
        if book is None:
            return False
        self.collection.remove(book)
        return True

    def find_by_author(self, author):
        return [book for book in self.collection if author.lower() in book.author.lower()]

    def find_by_genre(self, genre):
        return [book for book in self.collection if book.genre.lower() == genre.lower()]

    def get_available_books(self):
        return [book for book in self.collection if book.available]

    def get_checked_out_books(self):
        return [book for book in self.collection if not book.available]

    def generate_report(self):
        lines = [f"Library report: {self.name}", f"Total books: {len(self.collection)}",
                 f"Available: {len(self.get_available_books())}",
                 f"Unavailable: {len(self.get_checked_out_books())}"]
        for label, cls in (("Normal books", Book), ("Ebooks", EBook),
                           ("Audiobooks", AudioBook), ("Reference books", ReferenceBook)):
            count = sum(isinstance(book, cls) and (cls is not Book or type(book) is Book)
                        for book in self.collection)
            lines.append(f"{label}: {count}")
        lines.append("Unavailable includes reference books kept in the library.")
        return "\n".join(lines)

    def to_data(self):
        return {"name": self.name, "books": [
            {"type": type(book).__name__, **vars(book)} for book in self.collection
        ]}

    @classmethod
    def load(cls, path):
        """Load a validated library from JSON; leave existing objects untouched on failure."""
        try:
            with path.open("r", encoding="utf-8") as file:
                data = json.load(file)
            cls.validate_collection(data)
            library = cls(data["name"])
            library.collection = cls.books_from_data(data["books"])
            return library
        except (OSError, UnicodeError, ValueError, TypeError, OverflowError) as error:
            print(f"Could not load {path.name}: {error}")
            return None

    def save(self, path, new=False):
        """Write JSON safely, without overwriting a new collection's file."""
        temporary_path = None
        try:
            if new:
                with path.open("x", encoding="utf-8") as file:
                    json.dump(self.to_data(), file, indent=4, ensure_ascii=False, allow_nan=False)
                    file.write("\n")
                return True
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                             prefix=".book-", suffix=".tmp", delete=False) as file:
                temporary_path = Path(file.name)
                json.dump(self.to_data(), file, indent=4, ensure_ascii=False, allow_nan=False)
                file.write("\n")
            os.replace(temporary_path, path)
            return True
        except (OSError, ValueError, TypeError) as error:
            if temporary_path is not None:
                try:
                    temporary_path.unlink(missing_ok=True)
                except OSError:
                    pass
            print(f"Could not save the collection: {error}")
            return False


    @staticmethod
    def validate_collection(collection):
        """Validate raw JSON data before converting it into Book objects."""
        if (not isinstance(collection, dict) or not isinstance(collection.get("name"), str)
                or not collection["name"].strip() or not isinstance(collection.get("books"), list)):
            raise ValueError("Expected a collection name and books list.")
        for book in collection["books"]:
            if (not isinstance(book, dict) or any(not isinstance(book.get(key), str)
                                                 or not book[key].strip()
                                                 for key in ("title", "author", "isbn", "genre"))
                    or type(book.get("year")) is not int):
                raise ValueError("Invalid book details.")
            if "available" in book and type(book["available"]) is not bool:
                raise ValueError("Book availability must be true or false.")
            if "borrower" in book and book["borrower"] is not None and not isinstance(book["borrower"], str):
                raise ValueError("Book borrower must be a name or null.")
            kind = book.get("type", "Book")
            if kind not in ("Book", "EBook", "AudioBook", "ReferenceBook"):
                raise ValueError("Unknown book type.")
            if kind in ("EBook", "AudioBook"):
                text_field, number_field = (("file_format", "file_size_mb") if kind == "EBook"
                                            else ("narrator", "duration_hours"))
                number = book.get(number_field)
                if (not isinstance(book.get(text_field), str) or not book[text_field].strip()
                        or type(number) not in (int, float) or not math.isfinite(number) or number < 0):
                    raise ValueError("Invalid type-specific book details.")
            if kind == "EBook" and (type(book.get("active_downloads", 0)) is not int
                                    or book.get("active_downloads", 0) < 0):
                raise ValueError("Invalid download count.")
            if kind == "ReferenceBook" and (type(book.get("edition")) is not int or book["edition"] < 1):
                raise ValueError("Invalid reference edition.")


    @staticmethod
    def books_from_data(book_data):
        """Create Book objects while preserving saved lending status."""
        books = []
        for data in book_data:
            args = [data[key] for key in ("title", "author", "isbn", "year", "genre")]
            kind = data.get("type", "Book")
            if kind == "EBook":
                book = EBook(*args, data["file_format"], data["file_size_mb"])
                book.active_downloads = data.get("active_downloads", 0)
            elif kind == "AudioBook":
                book = AudioBook(*args, data["narrator"], data["duration_hours"])
            elif kind == "ReferenceBook":
                book = ReferenceBook(*args, data["edition"])
            else:
                book = Book(*args)
            if kind in ("Book", "AudioBook"):
                book.available = data.get("available", True)
                book.borrower = data.get("borrower") if not book.available else None
            books.append(book)
        return books


def clear_screen():
    """Clear the terminal when running interactively."""
    if os.isatty(1):
        os.system("cls" if os.name == "nt" else "clear")


def print_table(headers, rows, status_labels=None, right_aligned=()):
    """Size columns to their contents and separate them with two spaces."""
    widths = [max(len(header), *(len(row[index]) for row in rows))
              for index, header in enumerate(headers)]

    def format_row(row):
        return "  ".join(value.rjust(widths[index]) if index in right_aligned
                         else value.ljust(widths[index])
                         for index, value in enumerate(row)).rstrip()

    print(format_row(headers))
    print("-" * (sum(widths) + 2 * (len(widths) - 1)))
    for index, row in enumerate(rows):
        print(format_row(row))
        if status_labels and status_labels[index]:
            print(" " * (sum(widths[:-1]) + 2 * (len(widths) - 1)) + status_labels[index])


def print_book_table(indexed_books):
    """Show availability for normal books and the type for subclasses."""
    labels = {EBook: "Ebook", AudioBook: "Audiobook", ReferenceBook: "Ref Book"}
    rows = [(str(index), book.isbn, book.title, book.author, str(book.year), book.genre,
             labels.get(type(book), "Available" if book.available else "Checked-Out"))
            for index, book in indexed_books]
    print_table(("#", "ISBN", "Title", "Author", "Year", "Genre", "Status"),
                rows, right_aligned=(0, 4))


def display_stats(collection):
    """Show lending status and type-specific details for each book."""
    print(f"\nLibrary Status: {collection.name}")
    rows = []
    labels = {Book: "Normal Book", EBook: "Ebook", AudioBook: "Audiobook", ReferenceBook: "Ref Book"}
    for book in collection.collection:
        if isinstance(book, EBook):
            status = f"{book.get_status()} | {book.get_download_info()}"
        elif isinstance(book, ReferenceBook):
            status = book.get_reference_info()
        else:
            status = "Available" if book.available else f"Checked Out by {book.borrower}"
            if isinstance(book, AudioBook):
                status += f" | {book.get_listening_info()}"
        rows.append((book.isbn, book.title, book.author, labels[type(book)], status))
    if rows:
        print_table(("ISBN", "Title", "Author", "Type", "Library Status"), rows)
    else:
        print("No books in this collection.")


def display_books(collection):
    """Clear the screen and display a collection in a readable table."""
    clear_screen()
    print("---[LIBRARY BOOK MANAGEMENT SYSTEM]--------------------------------------------")
    print("Commands: List | Stats | Help | Instr | Home | Exit")
    print("Tools: Add | Remove | ISBN | Author | Genre | Report | ChkOut | Return | Sort | Ava")
    print("--------------------------------------------------------------------------------")
    print(f"Collection: {collection.name}")
    books = collection.collection
    if not books:
        print("No books in this collection.")
        return
    print()
    print_book_table(list(enumerate(books, 1)))


def display_book_list(name, books, original_books=None):
    """Display a supplied list; optionally retain indexes from the full collection."""
    if original_books is None:
        view = Library(name)
        view.collection = books
        display_books(view)
        return
    clear_screen()
    print("---[LIBRARY BOOK MANAGEMENT SYSTEM]--------------------------------------------")
    print("Commands: List | Stats | Help | Instr | Home | Exit")
    print("Tools: Add | Remove | ISBN | Author | Genre | Report | ChkOut | Return | Sort | Ava")
    print("--------------------------------------------------------------------------------")
    print(f"Collection: {name}")
    if not books:
        print("No books in this view.")
        return
    print()
    print_book_table([(index, book) for index, book in enumerate(original_books, 1)
                      if book in books])


def load_collection():
    """List JSON collections in the project folder and load the selected one."""
    paths = sorted(BASE_DIRECTORY.glob("*.json"), key=lambda path: path.name.lower())
    if not paths:
        print("No saved collections found in the project folder.")
        return None
    print("\nSAVED COLLECTIONS")
    for index, path in enumerate(paths, 1):
        print(f"{index}. {path.name}")
    while True:
        choice = input("Select collection index (or Home): ").strip()
        if choice.lower() == "home":
            return None
        if choice.lower() == "exit":
            raise SystemExit
        if choice.isdigit() and 1 <= int(choice) <= len(paths):
            break
        print("Enter a displayed collection index.")
    path = paths[int(choice) - 1]
    library = Library.load(path)
    return (library, path) if library is not None else None


def prompt_text(label):
    while True:
        value = input(f"{label}: ").strip()
        if value:
            return value
        print(f"{label} cannot be empty.")


def prompt_year():
    while True:
        value = input("Year: ").strip()
        if value.isdigit():
            return int(value)
        print("Enter a whole-number year.")


def create_book(number, total):
    print(f"\nBook {number} of {total}")
    print("1 - Normal Book\n2 - Ebook\n3 - Audio Book\n4 - Ref book")
    while True:
        kind = input("Select book type (1-4): ").strip()
        if kind in ("1", "2", "3", "4"):
            break
        print("Enter 1, 2, 3, or 4.")
    args = (prompt_text("Title"), prompt_text("Author"), prompt_text("ISBN"),
            prompt_year(), prompt_text("Genre"))
    if kind == "2":
        return EBook(*args, prompt_text("File format"), prompt_number("File size in MB"))
    if kind == "3":
        return AudioBook(*args, prompt_text("Narrator"), prompt_number("Duration in hours"))
    if kind == "4":
        while True:
            edition = input("Edition: ").strip()
            if edition.isascii() and edition.isdigit() and int(edition) > 0:
                return ReferenceBook(*args, int(edition))
            print("Enter a positive whole-number edition.")
    return Book(*args)


def prompt_number(label):
    while True:
        try:
            value = float(input(f"{label}: ").strip())
            if math.isfinite(value) and value >= 0:
                return value
        except ValueError:
            pass
        print("Enter a non-negative finite number.")


def new_collection():
    """Create a collection, collect book details, and save it as JSON."""
    while True:
        answer = input("Number of books to enter (or Home): ").strip()
        if answer.lower() == "home":
            return None
        if answer.lower() == "exit":
            raise SystemExit
        if answer.isdigit() and int(answer) > 0:
            break
        print("Enter a whole number greater than zero.")
    books = [create_book(number, int(answer)) for number in range(1, int(answer) + 1)]
    while True:
        name = prompt_text("Collection name to save as")
        path = BASE_DIRECTORY / f"{name}.json"
        if path.exists():
            print("That collection already exists. Choose another name.")
            continue
        break
    collection = Library(name)
    for book in books:
        collection.add_book(book)
    if not collection.save(path, new=True):
        return None
    return collection, path


def choose_book(books, prompt, unavailable_only=False):
    choices = [(index, book) for index, book in enumerate(books, 1)
               if not unavailable_only or (not book.available and not isinstance(book, ReferenceBook))]
    if not choices:
        print("There are no matching books.")
        return None
    while True:
        answer = input(prompt).strip()
        if answer.lower() in ("home", "cancel"):
            return None
        if answer.isdigit() and any(index == int(answer) for index, _ in choices):
            return books[int(answer) - 1]
        print("Enter an index shown in the table, or Cancel.")


def show_instructions():
    try:
        print("\n" + (CONFIG_DIRECTORY / "instruction.txt").read_text(encoding="utf-8"))
    except (OSError, UnicodeError) as error:
        print(f"Could not load instructions: {error}")


def show_help():
    """Display command descriptions and usage from the configuration file."""
    path = CONFIG_DIRECTORY / "book_tools.json"
    try:
        with path.open("r", encoding="utf-8") as file:
            commands = json.load(file)
        if not isinstance(commands, list) or any(
            not isinstance(item, dict) or any(not isinstance(item.get(key), str)
                                              for key in ("command", "description", "usage"))
            for item in commands
        ):
            raise ValueError("Expected a list of commands with description and usage.")
        print("\nCOMMANDS AND TOOLS")
        for item in commands:
            print(f"\n{item['command']}: {item['description']}")
            print(f"  Usage: {item['usage']}")
    except (OSError, UnicodeError, ValueError) as error:
        print(f"Could not load command help: {error}")


def command_mode(collection, path):
    """Run commands for a loaded collection."""
    display_books(collection)
    while True:
        command = input("\nEnter command: ").strip().lower()
        if command == "home":
            return
        if command == "exit":
            raise SystemExit
        if command == "list":
            display_books(collection)
        elif command == "stats":
            display_stats(collection)
        elif command == "add":
            book = create_book(1, 1)
            collection.add_book(book)
            if collection.save(path):
                display_books(collection)
                print(f"'{book.title}' added and collection saved.")
            else:
                collection.collection.remove(book)
        elif command == "remove":
            display_books(collection)
            book = choose_book(collection.collection, "Book index to remove (or Cancel): ")
            if book is None:
                continue
            index = collection.collection.index(book)
            collection.collection.pop(index)
            if collection.save(path):
                print(f"'{book.title}' removed and collection saved.")
            else:
                collection.collection.insert(index, book)
        elif command == "isbn":
            book = collection.find_by_isbn(prompt_text("ISBN"))
            display_book_list("ISBN search results", [book] if book else [], collection.collection)
        elif command == "author":
            matches = collection.find_by_author(prompt_text("Author"))
            display_book_list("Author search results", matches, collection.collection)
        elif command == "genre":
            matches = collection.find_by_genre(prompt_text("Genre"))
            display_book_list("Genre search results", matches, collection.collection)
        elif command == "report":
            print("\n" + collection.generate_report())
        elif command == "chkout":
            display_books(collection)
            book = choose_book(collection.collection, "Book index to check out (or Cancel): ")
            if book is None:
                continue
            if isinstance(book, ReferenceBook):
                book.check_out("")
                continue
            if isinstance(book, EBook):
                book.check_out(None)
                if collection.save(path):
                    print(f"'{book.title}' downloaded. {book.get_status()}")
                else:
                    book.active_downloads -= 1
                continue
            if not book.available:
                print(f"'{book.title}' is already checked out to {book.borrower}.")
                continue
            patron = prompt_text("Borrower name")
            if book.check_out(patron):
                if collection.save(path):
                    print(f"'{book.title}' checked out to {patron}.")
                else:
                    book.return_book()
        elif command == "return":
            unavailable = [book for book in collection.get_checked_out_books()
                           if not book.available and not isinstance(book, ReferenceBook)]
            display_book_list(f"{collection.name} - Checked-out books", unavailable,
                              collection.collection)
            book = choose_book(collection.collection, "Book index to return (or Cancel): ", True)
            if book is not None:
                borrower = book.borrower
                message = book.return_book()
                if collection.save(path):
                    print(message)
                else:
                    book.available, book.borrower = False, borrower
        elif command == "sort":
            display_book_list(f"{collection.name} - Sorted by title",
                              sorted(collection.collection, key=lambda book: book.title.lower()))
        elif command == "ava":
            available_books = collection.get_available_books()
            display_book_list(f"{collection.name} - Available books", available_books)
        elif command == "help":
            show_help()
        elif command == "instr":
            show_instructions()
        else:
            print("Enter a displayed command.")


def main():
    while True:
        clear_screen()
        print("=== Library Book Management System ===")
        print("1 - Load Collection")
        print("2 - Create New Book Collection")
        choice = input("Select an option (or Exit): ").strip().lower()
        if choice == "exit":
            print("Goodbye.")
            return
        if choice == "1":
            loaded = load_collection()
        elif choice == "2":
            loaded = new_collection()
        else:
            print("Enter 1, 2, or Exit.")
            input("Press Enter to continue.")
            continue
        if loaded is not None:
            command_mode(*loaded)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nGoodbye!")
