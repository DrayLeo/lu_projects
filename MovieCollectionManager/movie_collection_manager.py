"""Movie Collection Manager: create and load named JSON collections."""

import json
import math
import os
import tempfile
from pathlib import Path


BASE_DIRECTORY = Path(__file__).resolve().parent
CONFIG_DIRECTORY = BASE_DIRECTORY / "config"


class Movie:
    """Represent one movie and convert it to the collection's dictionary format."""

    def __init__(self, title, year, genres, rating):
        self.title = title
        self.year = year
        self.genres = list(genres)
        self.rating = rating

    def add_to_movie_dict(self):
        """Return the movie's fields as a JSON-compatible dictionary."""
        return {
            "title": self.title,
            "year": self.year,
            "genres": self.genres.copy(),
            "rating": self.rating,
        }


def clear_screen():
    """Clear the terminal when running interactively."""
    if os.isatty(1):
        os.system("cls" if os.name == "nt" else "clear")


def display_movies(collection):
    """Clear the screen and show the header and the movies held in memory."""
    clear_screen()
    print("---[MOVIE COLLECTION MANAGER]---------------------------------------------------")
    print("Commands: Help | Instr | Home | Exit")
    print("Tools: Add | Sort | Avg | Top3 | ByGenre | UpRate | genStat | GenCat | rtlkup")
    print("--------------------------------------------------------------------------------")
    print(f"Collection: {collection['name']}")
    if not collection["movies"]:
        print("No movies in this collection.")
        return
    title_width = max(5, *(len(movie["title"]) for movie in collection["movies"]))
    genre_width = max(6, *(len(" / ".join(movie["genres"])) for movie in collection["movies"]))
    print(f"\n{'#':>3}  {'Title':<{title_width}}  {'Year':>4}  {'Genres':<{genre_width}}  {'Rating':>6}")
    print("-" * (3 + title_width + genre_width + 20))
    for index, movie in enumerate(collection["movies"], 1):
        genres = " / ".join(movie["genres"])
        print(f"{index:>3}  {movie['title']:<{title_width}}  {movie['year']:>4}  "
              f"{genres:<{genre_width}}  {movie['rating']:>6g}")


def valid_name(name):
    """Check that a name can safely be used as a file name."""
    if not name or name in (".", "..") or name.endswith((".", " ")):
        return False
    if any(character in '<>:"/\\|?*' or ord(character) < 32 for character in name):
        return False
    reserved = ("CON", "PRN", "AUX", "NUL")
    reserved += tuple(f"{prefix}{number}" for prefix in ("COM", "LPT") for number in range(1, 10))
    return name.split(".")[0].upper() not in reserved


def load_collection():
    """List root JSON files by index and load the selected collection."""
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
        if choice.isascii() and choice.isdigit() and 1 <= int(choice) <= len(paths):
            break
        print("Enter a displayed collection index.")
    path = paths[int(choice) - 1]
    try:
        with path.open("r", encoding="utf-8") as file:
            collection = json.load(file)
        validate_collection(collection)
    except (OSError, ValueError, TypeError) as error:
        print(f"Could not load {path.name}: {error}")
        return None
    return collection, path


def validate_collection(collection):
    """Check loaded data before displaying it."""
    if (not isinstance(collection, dict) or not isinstance(collection.get("name"), str)
            or not collection["name"].strip() or not isinstance(collection.get("movies"), list)):
        raise ValueError("Expected a collection name and movies list")
    for movie in collection["movies"]:
        if (not isinstance(movie, dict) or not isinstance(movie.get("title"), str)
                or not movie["title"].strip() or type(movie.get("year")) is not int
                or not isinstance(movie.get("genres"), list) or not movie["genres"]
                or any(not isinstance(genre, str) or not genre.strip() for genre in movie["genres"])
                or type(movie.get("rating")) not in (int, float)
                or not math.isfinite(movie["rating"])):
            raise ValueError("Invalid movie details")


def find_top_rated(movies, n):
    """Return a new list containing the top n movies by rating."""
    ranked = sorted(movies, key=lambda movie: movie["rating"], reverse=True)
    return ranked[:n]


def sort_movies(movies, sort_key, reverse=False):
    """Return a sorted list without modifying the original collection."""
    if sort_key not in ("title", "year", "rating"):
        return movies
    return sorted(movies, key=lambda movie: movie[sort_key], reverse=reverse)


def get_average_rating(movies):
    """Return the average rating rounded to two decimal places."""
    if not movies:
        return 0.0
    total = 0.0
    for movie in movies:
        total += movie["rating"]
    return round(total / len(movies), 2)


def filter_by_genre(movies, genre):
    """Return movies containing the requested genre, ignoring capitalization."""
    matches = []
    for movie in movies:
        for movie_genre in movie["genres"]:
            if movie_genre.lower() == genre.lower():
                matches.append(movie)
                break
    return matches


def update_rating(movies, title, new_rating):
    """Update a movie's rating by title and return whether it was found."""
    for movie in movies:
        if movie["title"].lower() == title.lower():
            movie["rating"] = new_rating
            return True
    return False


def get_genre_stats(movies):
    """Return genres, their average ratings and counts, highest average first."""
    unique_genres = []
    for movie in movies:
        for genre in movie["genres"]:
            if genre not in unique_genres:
                unique_genres.append(genre)

    statistics = []
    for genre in unique_genres:
        ratings = []
        for movie in movies:
            if genre in movie["genres"]:
                ratings.append(movie["rating"])
        total = 0.0
        for rating in ratings:
            total += rating
        statistics.append((genre, round(total / len(ratings), 2), len(ratings)))
    return sorted(statistics, key=lambda item: item[1], reverse=True)


def build_genre_catalog(movies):
    """Group movies by the first genre in each movie's genres list."""
    catalog = {}
    for movie in movies:
        genre = movie["genres"][0]
        if genre in catalog:
            catalog[genre].append(movie)
        else:
            catalog[genre] = [movie]
    return catalog


def display_genre_catalog(catalog):
    """Display each primary genre's movies from highest to lowest rating."""
    print("\n===== Genre Catalog =====")
    if not catalog:
        print("No movies in this collection.")
    for genre, movies in catalog.items():
        print(f"\n{genre}:")
        for movie in sorted(movies, key=lambda item: item["rating"], reverse=True):
            print(f"  {movie['title']} ({movie['rating']:.1f})")


def get_rating_lookup(movies):
    """Return a dictionary mapping movie titles to ratings."""
    return {movie["title"]: movie["rating"] for movie in movies}


def normalize_title(title):
    """Ignore case, spaces, and punctuation when comparing movie titles."""
    return "".join(character for character in title.casefold() if character.isalnum())


def create_movie(number, count):
    """Prompt for movie details and return a movie dictionary."""
    print(f"\nMovie {number} of {count}")
    while True:
        title = input("Title: ").strip()
        if title:
            break
        print("Title is required.")
    while True:
        try:
            year = int(input("Year: ").strip())
            break
        except ValueError:
            print("Enter a whole-number year.")
    while True:
        genres = [genre.strip() for genre in input("Genres (comma-separated): ").split(",") if genre.strip()]
        if genres:
            break
        print("Enter at least one genre.")
    while True:
        try:
            rating = float(input("Rating: ").strip())
            if math.isfinite(rating):
                break
        except ValueError:
            pass
        print("Enter a finite numeric rating.")
    print("-----------------------------------------")
    return Movie(title, year, genres, rating).add_to_movie_dict()


def new_collection():
    """Enter the requested movies and save a named dictionary in JSON."""
    while True:
        answer = input("Number of movies to enter (or Home): ").strip()
        if answer.lower() == "home":
            return None
        if answer.lower() == "exit":
            raise SystemExit
        if answer.isascii() and answer.isdigit() and int(answer) > 0:
            count = int(answer)
            break
        print("Enter a whole number greater than zero.")
    movies = []
    for number in range(1, count + 1):
        movies.append(create_movie(number, count))
    while True:
        name = input("Collection name to save as (or Home): ").strip()
        if name.lower() == "home":
            return None
        if name.lower() == "exit":
            raise SystemExit
        if not valid_name(name):
            print("Enter a valid collection name.")
            continue
        path = BASE_DIRECTORY / f"{name}.json"
        if any(item.name.lower() == path.name.lower() for item in BASE_DIRECTORY.glob("*.json")):
            print("That collection already exists. Choose another name.")
            continue
        break
    collection = {"name": name, "movies": movies}
    try:
        with path.open("x", encoding="utf-8") as file:
            json.dump(collection, file, indent=4, ensure_ascii=False, allow_nan=False)
            file.write("\n")
    except OSError as error:
        print(f"Could not save collection: {error}")
        return None
    return collection, path


def save_collection(collection, path):
    """Save a collection safely, replacing the original only after writing succeeds."""
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                         prefix=".movie-", suffix=".tmp", delete=False) as file:
            temporary_path = Path(file.name)
            json.dump(collection, file, indent=4, ensure_ascii=False, allow_nan=False)
            file.write("\n")
        os.replace(temporary_path, path)
    except (OSError, ValueError) as error:
        if temporary_path is not None:
            try:
                temporary_path.unlink(missing_ok=True)
            except OSError:
                pass
        print(f"Could not save the collection: {error}")
        return False
    return True


def show_help():
    """Display the command descriptions from the configuration file."""
    path = CONFIG_DIRECTORY / "movie_tools.json"
    try:
        with path.open("r", encoding="utf-8") as file:
            tools = json.load(file)
        if not isinstance(tools, list):
            raise ValueError("Expected a list of tools")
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


def command_mode(collection, path):
    """Show the current collection and wait for a command."""
    display_movies(collection)
    while True:
        command = input("\nEnter command: ").strip().lower()
        if command == "home":
            clear_screen()
            return
        if command == "exit":
            raise SystemExit
        if command == "add":
            movie = create_movie(1, 1)
            collection["movies"].append(movie)
            if save_collection(collection, path):
                display_movies(collection)
                print("Movie added and collection saved.")
            else:
                collection["movies"].pop()
        elif command == "sort":
            sort_key = input("Sort by title, year, or rating: ").strip().lower()
            if sort_key not in ("title", "year", "rating"):
                print("Unknown sort field. Collection order unchanged.")
                continue
            while True:
                direction = input('Order (Enter "A" for ascending "D" descending): ').strip().lower()
                if direction in ("a", "d"):
                    break
                print("Enter A or D.")
            sorted_movies = sort_movies(collection["movies"], sort_key, direction == "d")
            display_movies({"name": f"{collection['name']} - Sorted by {sort_key}", "movies": sorted_movies})
        elif command == "avg":
            print(f"Collection average rating: {get_average_rating(collection['movies']):.2f}")
        elif command == "top3":
            top_movies = find_top_rated(collection["movies"], 3)
            display_movies({"name": "Top 3 Rated Movies", "movies": top_movies})
            print(f"\nCollection average rating: {get_average_rating(collection['movies']):.2f}")
        elif command == "bygenre":
            genre = input("Genre: ").strip()
            matches = filter_by_genre(collection["movies"], genre)
            display_movies({"name": f"Movies in {genre}", "movies": matches})
            if not matches:
                print(f"No movies match the genre '{genre}'.")
        elif command == "uprate":
            title = input("Movie title: ").strip()
            while True:
                try:
                    new_rating = float(input("New rating: ").strip())
                    if math.isfinite(new_rating):
                        break
                except ValueError:
                    pass
                print("Enter a finite numeric rating.")
            # Keep the previous rating so an unsuccessful save can be undone.
            previous_ratings = [movie["rating"] for movie in collection["movies"]]
            if update_rating(collection["movies"], title, new_rating):
                if save_collection(collection, path):
                    display_movies(collection)
                    print("Rating updated and collection saved.")
                else:
                    for movie, rating in zip(collection["movies"], previous_ratings):
                        movie["rating"] = rating
            else:
                print("Movie title not found.")
        elif command == "genstat":
            statistics = get_genre_stats(collection["movies"])
            print("\n===== Genre Statistics =====")
            if not statistics:
                print("No genres in this collection.")
            else:
                width = max(5, *(len(genre) for genre, _, _ in statistics))
                print(f"{'Genre':<{width}}  {'Avg Rating':>10}  {'Count':>5}")
                print("-" * (width + 19))
                for genre, average, count in statistics:
                    print(f"{genre:<{width}}  {average:>10.2f}  {count:>5}")
        elif command == "gencat":
            catalog = build_genre_catalog(collection["movies"])
            display_genre_catalog(catalog)
        elif command == "rtlkup":
            lookup = get_rating_lookup(collection["movies"])
            title = input("Movie title: ").strip()
            if title in lookup:
                print(f"{title}: {lookup[title]:g}")
            else:
                normalized = normalize_title(title)
                matches = [name for name in lookup if normalized and normalize_title(name) == normalized]
                if len(matches) == 1:
                    print(f"{matches[0]}: {lookup[matches[0]]:g}")
                elif matches:
                    print("Multiple titles match. Enter the exact title: " + ", ".join(matches))
                else:
                    print("Movie title not found.")
        elif command == "help":
            show_help()
        elif command == "instr":
            show_instructions()
        else:
            print("Enter a displayed command.")


def main():
    """Present the load and new collection menu."""
    while True:
        print("\nMOVIE COLLECTION MANAGER")
        print("1 - Load Collection")
        print("2 - Enter New movie")
        choice = input("Select an option (or Exit): ").strip().lower()
        if choice == "exit":
            return
        if choice == "1":
            result = load_collection()
        elif choice == "2":
            result = new_collection()
        else:
            print("Choose option 1 or 2.")
            continue
        if result is not None:
            collection, path = result
            command_mode(collection, path)


if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt, SystemExit):
        print("\nGoodbye!")
