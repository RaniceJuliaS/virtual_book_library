from flask import Flask, request, jsonify, render_template, redirect, session
import requests
from urllib.parse import quote
import sqlite3

app = Flask(__name__)
app.secret_key = 'your_secret_key' 
def get_db_connection():
    conn = sqlite3.connect('your_database.db')
    conn.row_factory = sqlite3.Row
    return conn
@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        conn = get_db_connection()
        try:
            conn.execute('INSERT INTO users (username, password) VALUES (?, ?)', (username, password))
            conn.commit()
            return redirect('/')
        except sqlite3.IntegrityError:
            return 'Username already taken!'
        finally:
            conn.close()

    return render_template('signup.html')

@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        conn = get_db_connection()
        user = conn.execute('SELECT * FROM users WHERE username = ? AND password = ?', (username, password)).fetchone()
        conn.close()

        if user:
            session['user_id'] = user['id']
            session['username'] = user['username']
            return redirect('/welcome_page')
        else:
            return 'Invalid username or password!'

    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')

@app.route('/reviews', methods=['GET', 'POST'])
def reviews():
    conn = get_db_connection()

    if request.method == 'POST':
        if 'username' not in session:
            return redirect('/login')

        book_title = request.form['book_title']
        review = request.form['review']
        rating = request.form['rating']
        username = session['username']

        conn.execute('INSERT INTO reviews (book_title, username, review, rating) VALUES (?, ?, ?, ?)',
                     (book_title, username, review, rating))
        conn.commit()

    sort_by = request.args.get('sort', 'timestamp DESC')
    reviews = conn.execute(f'SELECT * FROM reviews ORDER BY {sort_by}').fetchall()
    conn.close()

    return render_template('reviews.html', reviews=reviews)


@app.route('/welcome_page')
def welcome():
    return render_template('welcome_page.html')

@app.route('/homepage')
def homepage():
    return render_template('homepage.html')

@app.route('/summary')
def summary():
    return render_template('summary.html')

@app.route('/submit_books')
def submit_books():
    return render_template('submit_books.html')

@app.route('/api/get-summary')
def get_summary():
    book_name = request.args.get('book')
    if not book_name:
        return jsonify({"error": "No book name provided"}), 400

    try:
        encoded_book_name = quote(book_name)
        url = f"https://openlibrary.org/search.json?title={encoded_book_name}"
        response = requests.get(url)

        if response.status_code != 200:
            return jsonify({"error": "Failed to fetch summary"}), 500

        data = response.json()
        docs = data.get('docs', [])
        if not docs:
            return jsonify({"error": "No book found"}), 404

        book = docs[0]
        title = book.get('title', 'Unknown Title')
        author = ', '.join(book.get('author_name', [])) if 'author_name' in book else 'Unknown Author'
        published = book.get('first_publish_year', 'Unknown Year')

        summary = None
        work_key = book.get('key')
        if work_key:
            work_url = f"https://openlibrary.org{work_key}.json"
            work_response = requests.get(work_url)
            if work_response.status_code == 200:
                work_data = work_response.json()
                desc = work_data.get('description')
                if isinstance(desc, dict):
                    summary = desc.get('value')
                elif isinstance(desc, str):
                    summary = desc

        if not summary:
            if 'first_sentence' in book and book['first_sentence']:
                summary = book['first_sentence'].get('value') if isinstance(book['first_sentence'], dict) else book['first_sentence']
            elif 'subtitle' in book:
                summary = book['subtitle']
            else:
                summary = "Summary not available for this book."

        cover_id = book.get('cover_i')
        cover_url = f"https://covers.openlibrary.org/b/id/{cover_id}-M.jpg" if cover_id else None

        return jsonify({
            "title": title,
            "author": author,
            "published": published,
            "summary": summary,
            "cover_url": cover_url
        })

    except Exception as e:
        print(f"[ERROR] {e}")
        return jsonify({"error": "Server error", "details": str(e)}), 500
@app.route('/genre')
def genre_page():
    genre = request.args.get('name')
    return render_template('genre.html', genre=genre)

@app.route('/api/genre-books')
def genre_books():
    genre = request.args.get('genre')
    if not genre:
        return jsonify({"error": "No genre provided"}), 400

    url = f'https://openlibrary.org/subjects/{genre.lower().replace(" ", "_")}.json?limit=50'

    try:
        response = requests.get(url)
        if response.status_code != 200:
            return jsonify({"error": "Failed to fetch books"}), 500

        data = response.json()
        books = data.get('works', [])
        results = []

        for book in books:
            results.append({
                'title': book.get('title', 'Unknown'),
                'author': ', '.join(a.get('name') for a in book.get('authors', [])),
                'cover_url': f"https://covers.openlibrary.org/b/id/{book.get('cover_id')}-M.jpg" if book.get('cover_id') else None,
                'id': book.get('key', '').split('/')[-1]  
            })

        return jsonify(results)

    except Exception as e:
        print(f"[ERROR] {e}")
        return jsonify({"error": "Server error", "details": str(e)}), 500

    
    

@app.route('/books')
def books():
    genre = request.args.get('genre', 'fiction')
    url = f'https://openlibrary.org/subjects/{genre.lower().replace(" ", "_")}.json?limit= 100'

    try:
        response = requests.get(url)
        if response.status_code != 200:
            return 'Failed to fetch books.'

        data = response.json()
        books = data.get('works', [])
        return render_template('books.html', books=books)

    except Exception as e:
        return f"Error: {e}"

@app.route('/add_to_wishlist', methods=['POST'])
def add_to_wishlist():
    if 'username' not in session:
        return redirect('/')

    title = request.form['title']
    author = request.form['author']
    cover_id = request.form['cover_id']
    username = session['username']

    conn = get_db_connection()
    conn.execute('''
        INSERT INTO wishlist (username, title, author, cover_id) VALUES (?, ?, ?, ?)
    ''', (username, title, author, cover_id))
    conn.commit()
    conn.close()

    return redirect('/wishlist')

@app.route('/wishlist')
def wishlist():
    if 'username' not in session:
        return redirect('/')

    username = session['username']
    conn = get_db_connection()
    books = conn.execute('SELECT * FROM wishlist WHERE username = ?', (username,)).fetchall()
    conn.close()

    return render_template('wishlist.html', books=books)
@app.route('/read/<book_id>')
def read_book(book_id):
    url = f"https://openlibrary.org/works/{book_id}.json"
    response = requests.get(url)

    if response.status_code == 200:
        book_data = response.json()
        title = book_data.get('title', 'No Title')
        description = book_data.get('description', 'No Description Available')
        if isinstance(description, dict):
            description = description.get('value', 'No Description Available')

        return render_template('read_book.html', title=title, description=description)
    else:
        return f"<h1>Book not found</h1>", 404


if __name__ == '__main__':
    app.run(debug=True)
