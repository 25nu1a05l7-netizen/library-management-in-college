"""Book reservation routes"""
from flask import Blueprint, render_template, request, session, redirect, url_for, flash, jsonify
from functools import wraps
from models import db, Member, Book, Reservation, Transaction
from utils.helpers import reserve_book, paginate_query, get_session_user

reservation_bp = Blueprint('reservation', __name__)


def login_required(f):
    """Decorator to check if user is logged in"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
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


@reservation_bp.route('/reserve', methods=['GET', 'POST'])
@login_required
def reserve_book_page():
    """Reserve a book (Member only)"""
    if session.get('user_type') != 'member':
        flash('Only members can reserve books', 'error')
        return redirect(url_for('auth.login'))
    
    member = get_session_user()
    if not member:
        session.clear()
        return redirect(url_for('auth.login'))
    
    if request.method == 'POST':
        book_id = request.form.get('book_id', type=int)
        
        if not book_id:
            flash('Please select a book to reserve.', 'error')
            return redirect(url_for('reservation.reserve_book_page'))
        
        success, message = reserve_book(member.id, book_id)
        
        if success:
            flash(message, 'success')
            return redirect(url_for('reservation.member_reservations'))
        else:
            flash(message, 'error')
            return redirect(url_for('reservation.reserve_book_page', book_id=book_id))
    
    selected_book_id = request.args.get('book_id', type=int)
    
    # Get unavailable books
    unavailable_books = Book.query.filter(
        Book.is_active == True,
        Book.quantity_available == 0
    ).order_by(Book.title).all()
    
    return render_template(
        'reservation/reserve_book.html',
        books=unavailable_books,
        selected_book_id=selected_book_id
    )


@reservation_bp.route('/my-reservations')
@login_required
def member_reservations():
    """View member's reservations"""
    if session.get('user_type') != 'member':
        flash('Only members can view reservations', 'error')
        return redirect(url_for('auth.login'))
    
    member = get_session_user()
    if not member:
        session.clear()
        return redirect(url_for('auth.login'))

    page = request.args.get('page', 1, type=int)
    
    query = Reservation.query.filter_by(member_id=member.id).order_by(Reservation.reservation_date.desc())
    paginated = paginate_query(query, page)
    
    return render_template(
        'reservation/member_reservations.html',
        reservations=paginated['items'],
        pagination=paginated
    )


@reservation_bp.route('/reservations')
@librarian_required
def view_all_reservations():
    """View all reservations (Librarian only)"""
    page = request.args.get('page', 1, type=int)
    filter_type = request.args.get('filter', 'all')
    
    query = Reservation.query.join(Member).filter(
        Member.is_active == True
    ).order_by(Reservation.reservation_date.desc())
    
    if filter_type == 'pending':
        query = query.filter_by(status='pending')
    elif filter_type == 'notified':
        query = query.filter_by(status='notified')
    
    paginated = paginate_query(query, page)
    
    return render_template(
        'reservation/reservations.html',
        reservations=paginated['items'],
        pagination=paginated,
        filter_type=filter_type
    )


@reservation_bp.route('/reservations/<int:reservation_id>/cancel', methods=['POST'])
@login_required
def cancel_reservation(reservation_id):
    """Cancel a reservation"""
    reservation = Reservation.query.get_or_404(reservation_id)
    
    # Check permission
    if session.get('user_type') == 'member':
        member = get_session_user()
        if not member:
            session.clear()
            return redirect(url_for('auth.login'))

        if reservation.member_id != member.id:
            flash('Unauthorized', 'error')
            return redirect(url_for('auth.login'))
    elif session.get('user_type') != 'librarian':
        flash('Unauthorized', 'error')
        return redirect(url_for('auth.login'))
    
    try:
        reservation.status = 'cancelled'
        db.session.commit()
        
        flash('Reservation cancelled successfully!', 'success')
        
        if session.get('user_type') == 'member':
            return redirect(url_for('reservation.member_reservations'))
        else:
            return redirect(url_for('reservation.view_all_reservations'))
    
    except Exception as e:
        db.session.rollback()
        flash(f'Error cancelling reservation: {str(e)}', 'error')
        
        if session.get('user_type') == 'member':
            return redirect(url_for('reservation.member_reservations'))
        else:
            return redirect(url_for('reservation.view_all_reservations'))


@reservation_bp.route('/api/can-reserve/<int:book_id>')
@login_required
def api_can_reserve(book_id):
    """Check if book can be reserved (API endpoint)"""
    book = Book.query.get(book_id)
    
    if not book or book.is_active == False:
        return jsonify({'can_reserve': False, 'reason': 'Invalid book'})
    
    if book.is_available():
        return jsonify({'can_reserve': False, 'reason': 'Book is available. Issue it instead.'})
    
    if session.get('user_type') == 'member':
        member = get_session_user()
        if not member:
            return jsonify({'can_reserve': False, 'reason': 'Invalid member'})
        
        # Check if already reserved
        existing = Reservation.query.filter_by(
            member_id=member.id,
            book_id=book_id,
            status='pending'
        ).first()
        
        if existing:
            return jsonify({'can_reserve': False, 'reason': 'Already reserved'})
    
    reservation_count = Reservation.query.join(Member).filter(
        Reservation.book_id == book_id,
        Reservation.status == 'pending',
        Member.is_active == True
    ).count()
    
    return jsonify({
        'can_reserve': True,
        'position_in_queue': reservation_count + 1
    })
