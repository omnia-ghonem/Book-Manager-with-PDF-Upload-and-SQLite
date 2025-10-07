import os
from fastapi import FastAPI, File, HTTPException, Request, Form, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from fastapi.templating import Jinja2Templates
import sqlite3

current_directory = os.getcwd()
BOOKS_PDF_DIR = os.path.join(current_directory, "files/pdf")
DB_FILE = os.path.join(current_directory, "db", "books.db")


app = FastAPI()

# Mount static folder for PDFs
# If the request was /files/pdf/1.pdf, it looks inside your files/pdf folder for a file called 1.pdf.
# name="books_pdf" just gives a label (a name) to this static route so you can refer to it later in your code or templates —
app.mount("/files/pdf", StaticFiles(directory=BOOKS_PDF_DIR), name="files/pdf")



class Book(BaseModel):

    title: str

    author: str

    pages: int

# Connect FastAPI to your 'templates' folder
templates = Jinja2Templates(directory=os.path.join(current_directory, "templates"))





# -----------------------
# SQLite helper functions
# -----------------------

def get_db_connection():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row  # rows can be accessed like dict
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            author TEXT NOT NULL,
            pages INTEGER NOT NULL
        )
    """)
    conn.commit()
    conn.close()

# Initialize the database
init_db()

# -----------------------
# Routes
# -----------------------


# This endpoint returns HTML, not JSON
@app.get("/")
def root(request: Request):
    return templates.TemplateResponse("home.html", {"request": {}})

@app.get("/books", response_class=HTMLResponse)

def read_home(request: Request):
    conn = get_db_connection()
    books = conn.execute("SELECT * FROM books").fetchall()
    conn.close()
    # Render the home page with a list of books.
    # Python dictionary that holds the data you want to send to the HTML page (the template)
    return templates.TemplateResponse("books.html", {"request": request, "books": books})

# templates → is a Jinja2Templates object that knows where to find your .html files.
# Jinja2 uses these variables inside the HTML template



@app.get("/books/{book_id}", response_class=HTMLResponse)

def book_page(request: Request, book_id: int):
    """Render a single book detail page"""
    conn = get_db_connection()
    book = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
    conn.close()
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    return templates.TemplateResponse("book.html", {"request": request, "book": book})






# 🟢 1. Show the Add Book form (GET)
@app.get("/add_book", response_class=HTMLResponse)
def show_add_book_form(request: Request):
    return templates.TemplateResponse("add_book.html", {"request": request})

@app.post("/add_book", response_class=HTMLResponse)

async def create_book(
    title: str = Form(...),
    author: str = Form(...),
    pages: int = Form(...),
    file: UploadFile = File(...)
):
    """Create a new book entry from the HTML form."""
    # ✅ Save the uploaded file in 'files/pdf' folder


    # Save uploaded PDF
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO books (title, author, pages) VALUES (?, ?, ?)",
                   (title, author, pages))
    book_id = cursor.lastrowid
    conn.commit()
    conn.close()

    file_path = os.path.join(BOOKS_PDF_DIR, f"{book_id}.pdf")
    with open(file_path, "wb") as f:
        f.write(await file.read())

    return RedirectResponse(url="/books", status_code=303)
