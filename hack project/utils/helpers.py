"""Helper functions for the library system"""
from datetime import datetime, timedelta
from functools import wraps
from flask import session, redirect, url_for, flash
from models import db, Member, Book, Transaction, Reservation
from config import Config


def login_required(f):
    """Decorator to check if user is logged in"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login to access this page', 'error')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function


def librarian_required(f):
    """Decorator to check if user is librarian"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if session.get('user_type') != 'librarian':
            flash('Unauthorized access', 'error')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function


def get_session_user():
    """Get current logged-in user from session"""
    user_id = session.get('user_id')
    user_type = session.get('user_type')
    
    if user_id and user_type == 'member':
        return Member.query.filter_by(id=user_id, is_active=True).first()
    elif user_id and user_type == 'librarian':
        return {'id': user_id, 'name': session.get('user_name'), 'type': 'librarian'}
    
    return None


def is_librarian():
    """Check if current user is librarian"""
    return session.get('user_type') == 'librarian'


def is_member():
    """Check if current user is member"""
    return session.get('user_type') == 'member'


def format_currency(amount):
    """Format amount as currency"""
    return f"Rs.{amount:.2f}"


def format_date(date):
    """Format date for display"""
    if not date:
        return '-'
    return date.strftime('%d-%m-%Y')


def format_datetime(dt):
    """Format datetime for display"""
    if not dt:
        return '-'
    return dt.strftime('%d-%m-%Y %H:%M:%S')


def paginate_query(query, page, per_page=None):
    """Paginate a query and return paginated data"""
    if per_page is None:
        per_page = Config.ITEMS_PER_PAGE
    
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    
    return {
        'items': pagination.items,
        'total': pagination.total,
        'pages': pagination.pages,
        'current_page': page,
        'has_next': pagination.has_next,
        'has_prev': pagination.has_prev,
        'next_page': pagination.next_num,
        'prev_page': pagination.prev_num
    }


def search_books(query_string):
    """Search books by title, author, ISBN, or genre"""
    search_term = f"%{query_string}%"
    
    books = Book.query.filter(
        db.or_(
            Book.title.ilike(search_term),
            Book.author.ilike(search_term),
            Book.isbn.ilike(search_term),
            Book.genre.ilike(search_term)
        ),
        Book.is_active == True
    ).all()
    
    return books


def check_member_can_issue_book(member_id):
    """Check if member can issue more books"""
    active_books = Transaction.query.join(Member).filter(
        Transaction.member_id == member_id,
        Transaction.return_date == None,
        Member.is_active == True
    ).count()
    
    return active_books < Config.MAX_BOOKS_PER_MEMBER


def check_book_can_be_issued(book_id):
    """Check if book is available for issuing"""
    book = Book.query.get(book_id)
    if not book:
        return False
    return book.quantity_available > 0


def issue_book(member_id, book_id):
    """
    Issue a book to a member
    Returns: (success: bool, message: str, transaction: Transaction or None)
    """
    member = Member.query.get(member_id)
    book = Book.query.get(book_id)
    
    if not member or not member.is_active:
        return (False, "Invalid member", None)
    
    if not book or not book.is_active:
        return (False, "Invalid book", None)
    
    if not check_member_can_issue_book(member_id):
        return (False, f"Member has reached maximum book limit ({Config.MAX_BOOKS_PER_MEMBER})", None)
    
    if not check_book_can_be_issued(book_id):
        return (False, "Book is not available", None)
    
    if member.fine_balance > 0:
        return (False, f"Member has outstanding fine of Rs.{member.fine_balance}. Clear it first.", None)
    
    try:
        # Create transaction
        issue_date = datetime.utcnow()
        due_date = issue_date + timedelta(days=Config.ISSUE_DURATION_DAYS)
        
        transaction = Transaction(
            member_id=member_id,
            book_id=book_id,
            issue_date=issue_date,
            due_date=due_date
        )
        
        # Update book availability
        book.quantity_available -= 1
        
        # Remove any reservations for this member on this book
        reservation = Reservation.query.filter_by(
            member_id=member_id,
            book_id=book_id,
            status='pending'
        ).first()
        
        if reservation:
            reservation.status = 'cancelled'
        
        db.session.add(transaction)
        db.session.commit()
        
        # Send notification
        from utils.notifications import notify_book_issued
        notify_book_issued(transaction)
        
        return (True, "Book issued successfully", transaction)
    
    except Exception as e:
        db.session.rollback()
        return (False, f"Error issuing book: {str(e)}", None)


def return_book(transaction_id):
    """
    Return a book
    Returns: (success: bool, message: str, fine_amount: float)
    """
    transaction = Transaction.query.get(transaction_id)
    
    if not transaction:
        return (False, "Invalid transaction", 0.0)
    
    if transaction.is_returned:
        return (False, "Book already returned", 0.0)
    
    try:
        member = transaction.member
        book = transaction.book
        
        # Set return date
        transaction.return_date = datetime.utcnow()
        
        # Calculate fine
        fine_amount = transaction.calculate_fine()
        transaction.is_returned = True
        
        # Update book availability
        book.quantity_available += 1
        
        # Update member fine balance
        if fine_amount > 0:
            member.fine_balance += fine_amount
        
        db.session.commit()
        
        # Send notification
        from utils.notifications import notify_book_returned
        notify_book_returned(transaction)
        
        # Check for pending reservations and notify
        check_and_notify_reservations(book_id=book.id)
        
        return (True, "Book returned successfully", fine_amount)
    
    except Exception as e:
        db.session.rollback()
        return (False, f"Error returning book: {str(e)}", 0.0)


def check_and_notify_reservations(book_id):
    """Check and notify members with pending reservations"""
    book = Book.query.get(book_id)
    
    if not book or book.quantity_available == 0:
        return
    
    # Get first pending reservation
    reservation = Reservation.query.join(Member).filter(
        Reservation.book_id == book_id,
        Reservation.status == 'pending',
        Member.is_active == True
    ).order_by(Reservation.reservation_date).first()
    
    if reservation:
        from utils.notifications import notify_book_available
        notify_book_available(reservation)


def reserve_book(member_id, book_id):
    """
    Reserve a book for a member
    Returns: (success: bool, message: str)
    """
    member = Member.query.get(member_id)
    book = Book.query.get(book_id)
    
    if not member or not member.is_active:
        return (False, "Invalid member")
    
    if not book:
        return (False, "Invalid book")
    
    if book.is_available():
        return (False, "Book is available. Please issue it instead of reserving.")
    
    # Check if there is already an active reservation for this member/book
    existing = Reservation.query.filter(
        Reservation.member_id == member_id,
        Reservation.book_id == book_id,
        Reservation.status.in_(['pending', 'notified'])
    ).first()
    
    if existing:
        return (False, "You already have an active reservation for this book")
    
    try:
        reservation = Reservation(
            member_id=member_id,
            book_id=book_id
        )
        
        db.session.add(reservation)
        db.session.commit()
        
        return (True, "Book reserved successfully")
    
    except Exception as e:
        db.session.rollback()
        return (False, f"Error reserving book: {str(e)}")


def calculate_member_stats(member_id):
    """Calculate statistics for a member"""
    member = Member.query.filter_by(id=member_id, is_active=True).first()
    
    if not member:
        return None
    
    total_transactions = Transaction.query.filter_by(member_id=member_id).count()
    active_transactions = Transaction.query.filter_by(member_id=member_id, return_date=None).count()
    completed_transactions = Transaction.query.filter_by(member_id=member_id, is_returned=True).count()
    
    pending_reservations = Reservation.query.filter_by(
        member_id=member_id,
        status='pending'
    ).count()
    
    # Get overdue books
    overdue_transactions = []
    for t in Transaction.query.filter_by(member_id=member_id, return_date=None).all():
        if t.is_overdue():
            overdue_transactions.append(t)
    
    return {
        'total_transactions': total_transactions,
        'active_books': active_transactions,
        'completed_transactions': completed_transactions,
        'pending_reservations': pending_reservations,
        'overdue_books': len(overdue_transactions),
        'fine_balance': member.fine_balance
    }


def get_monthly_fine_collection(year, month):
    """Get fine collection for a specific month"""
    from sqlalchemy import extract
    
    fines = db.session.query(
        db.func.sum(Transaction.fine_amount).label('total')
    ).join(Member).filter(
        extract('year', Transaction.return_date) == year,
        extract('month', Transaction.return_date) == month,
        Transaction.fine_amount > 0,
        Member.is_active == True
    ).first()
    
    return fines[0] if fines and fines[0] else 0.0
