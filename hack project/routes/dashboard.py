"""Dashboard routes"""
from flask import Blueprint, render_template, session, redirect, url_for
from functools import wraps
from models import db, Member, Book, Transaction, Reservation
from utils.recommendations import get_top_borrowed_books, get_top_readers
from utils.helpers import calculate_member_stats, get_session_user

dashboard_bp = Blueprint('dashboard', __name__)


def login_required(f):
    """Decorator to check if user is logged in"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function


@dashboard_bp.route('/librarian-dashboard')
@login_required
def librarian_dashboard():
    """Librarian dashboard"""
    if session.get('user_type') != 'librarian':
        return redirect(url_for('auth.login'))
    
    # Get statistics
    total_books = Book.query.filter_by(is_active=True).count()
    available_books = Book.query.filter(Book.is_active == True, Book.quantity_available > 0).count()
    total_members = Member.query.filter_by(is_active=True).count()
    active_transactions = Transaction.query.join(Member).filter(
        Transaction.return_date == None,
        Member.is_active == True
    ).count()
    overdue_transactions = []
    
    for t in Transaction.query.join(Member).filter(
        Transaction.return_date == None,
        Member.is_active == True
    ).all():
        if t.is_overdue():
            overdue_transactions.append(t)
    
    pending_reservations = Reservation.query.join(Member).filter(
        Reservation.status == 'pending',
        Member.is_active == True
    ).count()
    
    # Get top borrowed books
    top_books = get_top_borrowed_books(5)
    
    # Get top readers
    top_readers = get_top_readers(5)
    
    stats = {
        'total_books': total_books,
        'available_books': available_books,
        'total_members': total_members,
        'active_transactions': active_transactions,
        'overdue_transactions': len(overdue_transactions),
        'pending_reservations': pending_reservations
    }
    
    return render_template(
        'dashboard.html',
        user_type='librarian',
        stats=stats,
        top_books=top_books,
        top_readers=top_readers
    )


@dashboard_bp.route('/member-dashboard')
@login_required
def member_dashboard():
    """Member dashboard"""
    if session.get('user_type') != 'member':
        return redirect(url_for('auth.login'))
    
    member = get_session_user()
    if not member:
        session.clear()
        return redirect(url_for('auth.login'))

    stats = calculate_member_stats(member.id)
    
    # Get active transactions
    active_transactions = Transaction.query.filter_by(
        member_id=member.id,
        return_date=None
    ).all()
    
    # Get pending reservations
    pending_reservations = Reservation.query.filter_by(
        member_id=member.id,
        status='pending'
    ).all()
    
    return render_template(
        'dashboard.html',
        user_type='member',
        member=member,
        stats=stats,
        active_transactions=active_transactions,
        pending_reservations=pending_reservations
    )


@dashboard_bp.route('/')
def index():
    """Home page - redirect to appropriate dashboard"""
    if 'user_id' in session:
        if session.get('user_type') == 'librarian':
            return redirect(url_for('dashboard.librarian_dashboard'))
        elif session.get('user_type') == 'member':
            return redirect(url_for('dashboard.member_dashboard'))
    
    return redirect(url_for('auth.login'))
