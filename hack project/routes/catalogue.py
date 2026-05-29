"""Catalogue routes for book management"""
from flask import Blueprint, render_template, request, session, redirect, url_for, flash, jsonify
from functools import wraps
from models import db, Book, Member, Reservation, Transaction
from utils.helpers import paginate_query, search_books, login_required

catalogue_bp = Blueprint('catalogue', __name__)


def librarian_required(f):
    """Decorator to check if user is librarian"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if session.get('user_type') != 'librarian':
            flash('Unauthorized access', 'error')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function


@catalogue_bp.route('/books', methods=['GET'])
def view_books():
    """View all books with search and pagination"""
    page = request.args.get('page', 1, type=int)
    search_query = request.args.get('search', '').strip()
    
    if search_query:
        query = Book.query.filter(
            db.or_(
                Book.title.ilike(f'%{search_query}%'),
                Book.author.ilike(f'%{search_query}%'),
                Book.isbn.ilike(f'%{search_query}%'),
                Book.genre.ilike(f'%{search_query}%')
            ),
            Book.is_active == True
        ).order_by(Book.title)
    else:
        query = Book.query.filter_by(is_active=True).order_by(Book.title)
    
    paginated = paginate_query(query, page)
    
    return render_template(
        'catalogue/books.html',
        books=paginated['items'],
        pagination=paginated,
        search_query=search_query
    )


@catalogue_bp.route('/books/<int:book_id>', methods=['GET'])
def view_book_detail(book_id):
    """View book details"""
    book = Book.query.get_or_404(book_id)
    
    # Get reservation count
    reservation_count = Reservation.query.join(Member).filter(
        Reservation.book_id == book_id,
        Reservation.status == 'pending',
        Member.is_active == True
    ).count()
    
    return render_template(
        'catalogue/book_detail.html',
        book=book,
        reservation_count=reservation_count
    )


@catalogue_bp.route('/books/add', methods=['GET', 'POST'])
@librarian_required
def add_book():
    """Add new book (Librarian only)"""
    if request.method == 'POST':
        try:
            title = request.form.get('title', '').strip()
            author = request.form.get('author', '').strip()
            isbn = request.form.get('isbn', '').strip()
            genre = request.form.get('genre', '').strip()
            publication_year = request.form.get('publication_year', type=int)
            edition = request.form.get('edition', '').strip()
            quantity_total = request.form.get('quantity_total', type=int, default=1)
            description = request.form.get('description', '').strip()
            tags = request.form.get('tags', '').strip()
            
            # Validation
            if not title or not author or not isbn or not genre:
                flash('Please fill all required fields', 'error')
                return redirect(url_for('catalogue.add_book'))
            
            # Check if ISBN already exists
            if Book.query.filter_by(isbn=isbn).first():
                flash('ISBN already exists', 'error')
                return redirect(url_for('catalogue.add_book'))
            
            book = Book(
                title=title,
                author=author,
                isbn=isbn,
                genre=genre,
                publication_year=publication_year,
                edition=edition,
                quantity_total=quantity_total,
                quantity_available=quantity_total,
                description=description,
                tags=tags
            )
            
            db.session.add(book)
            db.session.commit()
            
            flash(f'Book "{title}" added successfully!', 'success')
            return redirect(url_for('catalogue.view_books'))
        
        except Exception as e:
            db.session.rollback()
            flash(f'Error adding book: {str(e)}', 'error')
    
    return render_template('catalogue/add_book.html')


@catalogue_bp.route('/books/<int:book_id>/edit', methods=['GET', 'POST'])
@librarian_required
def edit_book(book_id):
    """Edit book details (Librarian only)"""
    book = Book.query.get_or_404(book_id)
    
    if request.method == 'POST':
        try:
            book.title = request.form.get('title', '').strip() or book.title
            book.author = request.form.get('author', '').strip() or book.author
            book.genre = request.form.get('genre', '').strip() or book.genre
            book.publication_year = request.form.get('publication_year', type=int) or book.publication_year
            book.edition = request.form.get('edition', '').strip() or book.edition
            book.description = request.form.get('description', '').strip()
            book.tags = request.form.get('tags', '').strip()
            
            new_quantity = request.form.get('quantity_total', type=int)
            if new_quantity:
                book.quantity_total = new_quantity
                # Update available quantity based on issued books
                issued_count = Transaction.query.join(Member).filter(
                    Transaction.book_id == book_id,
                    Transaction.return_date == None,
                    Member.is_active == True
                ).count()
                book.quantity_available = new_quantity - issued_count
            
            db.session.commit()
            flash('Book updated successfully!', 'success')
            return redirect(url_for('catalogue.view_book_detail', book_id=book.id))
        
        except Exception as e:
            db.session.rollback()
            flash(f'Error updating book: {str(e)}', 'error')
    
    return render_template('catalogue/edit_book.html', book=book)


@catalogue_bp.route('/books/<int:book_id>/delete', methods=['POST'])
@librarian_required
def delete_book(book_id):
    """Delete book (Librarian only)"""
    book = Book.query.get_or_404(book_id)
    
    try:
        # Soft delete
        book.is_active = False
        db.session.commit()
        flash('Book deleted successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting book: {str(e)}', 'error')
    
    return redirect(url_for('catalogue.view_books'))


@catalogue_bp.route('/api/search', methods=['GET'])
def api_search():
    """API endpoint for AJAX search"""
    query = request.args.get('q', '').strip()
    
    if not query or len(query) < 2:
        return jsonify([])
    
    books = search_books(query)
    
    results = [{
        'id': book.id,
        'title': book.title,
        'author': book.author,
        'isbn': book.isbn,
        'genre': book.genre,
        'available': book.quantity_available > 0
    } for book in books[:10]]
    
    return jsonify(results)


@catalogue_bp.route('/books/genre/<genre>')
def filter_by_genre(genre):
    """Filter books by genre"""
    page = request.args.get('page', 1, type=int)
    
    query = Book.query.filter(
        Book.genre.ilike(genre),
        Book.is_active == True
    ).order_by(Book.title)
    
    paginated = paginate_query(query, page)
    
    return render_template(
        'catalogue/books.html',
        books=paginated['items'],
        pagination=paginated,
        filter_genre=genre
    )
