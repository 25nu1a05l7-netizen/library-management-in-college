"""Reports and analytics routes"""
from flask import Blueprint, render_template, request, session, redirect, url_for, flash
from functools import wraps
from datetime import datetime, timedelta
from models import db, Transaction, Member, Book, Reservation
from utils.recommendations import get_top_borrowed_books, get_top_readers
from utils.helpers import get_monthly_fine_collection

reports_bp = Blueprint('reports', __name__)


def librarian_required(f):
    """Decorator to check if user is librarian"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if session.get('user_type') != 'librarian':
            flash('Unauthorized access', 'error')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function


@reports_bp.route('/reports/dashboard')
@librarian_required
def reports_dashboard():
    """Reports and analytics dashboard"""
    
    # Get statistics
    total_transactions = Transaction.query.join(Member).filter(
        Member.is_active == True
    ).count()
    total_returned = Transaction.query.join(Member).filter(
        Transaction.is_returned == True,
        Member.is_active == True
    ).count()
    active_transactions = Transaction.query.join(Member).filter(
        Transaction.return_date == None,
        Member.is_active == True
    ).count()
    
    # Get overdue books
    overdue_transactions = []
    for t in Transaction.query.join(Member).filter(
        Transaction.return_date == None,
        Member.is_active == True
    ).all():
        if t.is_overdue():
            overdue_transactions.append(t)
    
    # Get top borrowed books
    top_books = get_top_borrowed_books(10)
    
    # Get top readers
    top_readers = get_top_readers(10)
    
    # Get monthly fine collection
    current_year = datetime.now().year
    current_month = datetime.now().month
    
    monthly_fine = get_monthly_fine_collection(current_year, current_month)
    
    # Get recent activity
    recent_transactions = Transaction.query.join(Member).filter(
        Member.is_active == True
    ).order_by(
        Transaction.issue_date.desc()
    ).limit(10).all()
    
    stats = {
        'total_transactions': total_transactions,
        'total_returned': total_returned,
        'active_transactions': active_transactions,
        'overdue_transactions': len(overdue_transactions),
        'monthly_fine_collection': monthly_fine
    }
    
    return render_template(
        'reports/dashboard.html',
        stats=stats,
        top_books=top_books,
        top_readers=top_readers,
        recent_transactions=recent_transactions,
        overdue_transactions=overdue_transactions[:10]
    )


@reports_bp.route('/reports/most-borrowed')
@librarian_required
def most_borrowed_books():
    """Report: Most borrowed books"""
    
    borrowed_stats = db.session.query(
        Book,
        db.func.count(Transaction.id).label('borrow_count')
    ).join(Transaction).filter(
        Book.is_active == True
    ).group_by(Book.id).order_by(
        db.desc('borrow_count')
    ).all()
    
    return render_template(
        'reports/most_borrowed.html',
        books=borrowed_stats
    )


@reports_bp.route('/reports/top-readers')
@librarian_required
def top_readers_report():
    """Report: Top readers"""
    
    reader_stats = db.session.query(
        Member,
        db.func.count(Transaction.id).label('borrow_count')
    ).join(Transaction).filter(
        Member.is_active == True
    ).group_by(Member.id).order_by(
        db.desc('borrow_count')
    ).all()
    
    return render_template(
        'reports/top_readers.html',
        readers=reader_stats
    )


@reports_bp.route('/reports/fine-collection')
@librarian_required
def fine_collection_report():
    """Report: Fine collection by month"""
    
    # Get fine data for last 12 months
    months_data = []
    
    for i in range(11, -1, -1):
        date = datetime.now() - timedelta(days=30*i)
        year = date.year
        month = date.month
        
        fine_amount = get_monthly_fine_collection(year, month)
        
        months_data.append({
            'month': date.strftime('%b %Y'),
            'fine_amount': fine_amount
        })
    
    # Get total pending fines
    total_pending_fines = db.session.query(
        db.func.sum(Member.fine_balance)
    ).filter(Member.is_active == True).scalar() or 0.0
    
    # Get members with pending fines
    members_with_fines = Member.query.filter(
        Member.fine_balance > 0,
        Member.is_active == True
    ).order_by(Member.fine_balance.desc()).all()
    
    return render_template(
        'reports/fine_collection.html',
        months_data=months_data,
        total_pending_fines=total_pending_fines,
        members_with_fines=members_with_fines
    )


@reports_bp.route('/reports/overdue-books')
@librarian_required
def overdue_books_report():
    """Report: Overdue books"""
    
    active_transactions = Transaction.query.join(Member).filter(
        Transaction.return_date == None,
        Member.is_active == True
    ).all()
    
    overdue_list = []
    for transaction in active_transactions:
        if transaction.is_overdue():
            overdue_days = transaction.get_overdue_days()
            fine_amount = overdue_days * 2
            
            overdue_list.append({
                'transaction': transaction,
                'overdue_days': overdue_days,
                'fine_amount': fine_amount
            })
    
    # Sort by overdue days (most overdue first)
    overdue_list.sort(key=lambda x: x['overdue_days'], reverse=True)
    
    total_overdue_fine = sum(item['fine_amount'] for item in overdue_list)
    
    return render_template(
        'reports/overdue_books.html',
        overdue_books=overdue_list,
        total_overdue_fine=total_overdue_fine
    )


@reports_bp.route('/reports/member-activity')
@librarian_required
def member_activity_report():
    """Report: Member activity and statistics"""
    
    # Get activity statistics
    members = Member.query.filter_by(is_active=True).all()
    
    member_stats = []
    for member in members:
        total_borrowed = Transaction.query.filter_by(member_id=member.id).count()
        current_issued = Transaction.query.filter_by(
            member_id=member.id,
            return_date=None
        ).count()
        
        overdue_count = 0
        for t in Transaction.query.filter_by(member_id=member.id, return_date=None).all():
            if t.is_overdue():
                overdue_count += 1
        
        member_stats.append({
            'member': member,
            'total_borrowed': total_borrowed,
            'current_issued': current_issued,
            'overdue_count': overdue_count,
            'fine_balance': member.fine_balance
        })
    
    # Sort by total borrowed (most active first)
    member_stats.sort(key=lambda x: x['total_borrowed'], reverse=True)
    
    return render_template(
        'reports/member_activity.html',
        member_stats=member_stats
    )


@reports_bp.route('/reports/genre-analysis')
@librarian_required
def genre_analysis_report():
    """Report: Genre-wise analysis"""
    
    genre_stats = db.session.query(
        Book.genre,
        db.func.count(Transaction.id).label('borrow_count'),
        db.func.count(db.distinct(Transaction.member_id)).label('unique_members')
    ).join(Transaction).join(Member).filter(
        Book.is_active == True,
        Member.is_active == True
    ).group_by(Book.genre).order_by(
        db.desc('borrow_count')
    ).all()
    
    return render_template(
        'reports/genre_analysis.html',
        genre_stats=genre_stats
    )


@reports_bp.route('/reports/inventory')
@librarian_required
def inventory_report():
    """Report: Inventory status"""
    
    books = Book.query.filter_by(is_active=True).order_by(Book.title).all()
    
    book_stats = []
    for book in books:
        issued_count = Transaction.query.join(Member).filter(
            Transaction.book_id == book.id,
            Transaction.return_date == None,
            Member.is_active == True
        ).count()
        
        reservation_count = Reservation.query.join(Member).filter(
            Reservation.book_id == book.id,
            Reservation.status == 'pending',
            Member.is_active == True
        ).count()
        
        book_stats.append({
            'book': book,
            'issued': issued_count,
            'available': book.quantity_available,
            'reservations': reservation_count
        })
    
    return render_template(
        'reports/inventory.html',
        books=book_stats
    )
