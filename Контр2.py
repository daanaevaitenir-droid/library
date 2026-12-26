import sqlite3
from abc import ABC, abstractmethod
from datetime import date


# ===== ЗАДАНИЕ 2: абстракция и инкапсуляция =====
class LibraryItem(ABC):
    def __init__(self, title):
        self.title = title

    @property
    def title(self):
        return self.__title  

    @title.setter
    def title(self, value):
        if not value.strip():
            raise ValueError("Название не может быть пустым")
        self.__title = value.strip()

    @abstractmethod
    def get_info(self):
        pass


# ===== ЗАДАНИЕ 4: миксин =====
class JsonExportMixin:
    def to_dict(self):
        return {"title": self.title, "author": self.author,
                "year": self.year, "duration": getattr(self, "duration", None)}


# ===== ЗАДАНИЕ 5: декоратор =====
def log_action(func):
    def wrapper(*args, **kwargs):
        print(f"[Выполняется: {func.__name__}]")
        return func(*args, **kwargs)
    return wrapper


# ===== ЗАДАНИЕ 1: базовый класс =====
class Book(JsonExportMixin, LibraryItem):
    def __init__(self, title, author, year):
        super().__init__(title)
        if not self.is_valid_year(year):
            raise ValueError("Некорректный год выпуска")
        self.author = author
        self.year = year

    def get_info(self):
        return f"«{self.title}», {self.author}, {self.year} г."

    # ----- ЗАДАНИЕ 3: магические и статический методы -----
    def __str__(self):
        return self.get_info()

    def __eq__(self, other):
        if not isinstance(other, Book):
            return NotImplemented
        return self.title.lower() == other.title.lower()

    @staticmethod
    def is_valid_year(year):
        return 0 < year <= date.today().year

    # ----- ЗАДАНИЕ 5: classmethod -----
    @classmethod
    def from_dict(cls, data):
        return cls(data["title"], data["author"], data["year"])


# ===== ЗАДАНИЕ 1: дочерний класс =====
class AudioBook(Book):
    def __init__(self, title, author, year, duration):
        super().__init__(title, author, year)
        self.duration = duration

    def get_info(self):
        return f"{super().get_info()} (аудиокнига, {self.duration} мин.)"

    @classmethod
    def from_dict(cls, data):
        return cls(data["title"], data["author"], data["year"], data["duration"])


# ===== ЗАДАНИЕ 6: поиск, O(n) =====
def find_book(books, title):
    checks = 0
    for book in books:
        checks += 1
        if book.title.lower() == title.strip().lower():
            return book, checks
    return None, checks


# ===== ЗАДАНИЕ 7: SQLite3 =====
class Database:
    def __init__(self):
        self.db = sqlite3.connect("library.db")
        self.db.execute("""CREATE TABLE IF NOT EXISTS books(
            id INTEGER PRIMARY KEY, title TEXT, author TEXT,
            year INTEGER, duration INTEGER)""")

    @log_action
    def add(self, book):
        self.db.execute(
            "INSERT INTO books (title, author, year, duration) "
            "VALUES (:title, :author, :year, :duration)", book.to_dict())
        self.db.commit()

    def get_all(self):
        result = []
        for row in self.db.execute(
                "SELECT id, title, author, year, duration FROM books"):
            data = dict(zip(("id", "title", "author", "year", "duration"), row))
            cls = Book if data["duration"] is None else AudioBook
            result.append((data["id"], cls.from_dict(data)))
        return result

    @log_action
    def update(self, book_id, book):
        data = book.to_dict()
        data["id"] = book_id
        cursor = self.db.execute(
            "UPDATE books SET title = :title, author = :author, "
            "year = :year, duration = :duration WHERE id = :id", data)
        self.db.commit()
        return cursor.rowcount > 0

    @log_action
    def delete(self, book_id):
        cursor = self.db.execute("DELETE FROM books WHERE id = ?", (book_id,))
        self.db.commit()
        return cursor.rowcount > 0


# ===== КОНСОЛЬНОЕ МЕНЮ =====
def input_book():
    title = input("Название: ")
    author = input("Автор: ")
    year = int(input("Год выпуска: "))
    duration = input("Минуты (Enter, если не аудиокнига): ")
    if duration:
        return AudioBook(title, author, year, int(duration))
    return Book(title, author, year)


db = Database()

while True:
    print("\n1-Добавить 2-Список 3-Поиск 4-Изменить 5-Удалить 0-Выход")
    choice = input("Выбор: ")
    try:
        if choice == "1":
            book = input_book()
            if book in [b for _, b in db.get_all()]:
                print("Такая книга уже есть")
            else:
                db.add(book)
        elif choice == "2":
            for book_id, book in db.get_all():
                print(f"{book_id}. {book}")
        elif choice == "3":
            books = [b for _, b in db.get_all()]
            book, checks = find_book(books, input("Название: "))
            print(book if book else "Не найдено")
            print(f"Проверок: {checks}")
        elif choice == "4":
            book_id = int(input("ID книги: "))
            if not db.update(book_id, input_book()):
                print("Нет книги с таким ID")
        elif choice == "5":
            if not db.delete(int(input("ID книги: "))):
                print("Нет книги с таким ID")
        elif choice == "0":
            break
    except ValueError as error:
        print(f"Ошибка: {error}")

db.db.close()