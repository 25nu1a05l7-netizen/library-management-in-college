"""Transaction routes for issuing and returning books"""
from flask import Blueprint, render_template, request, session, redirect, url_for, flash, jsonify
from functools import wraps
from models import db, Transaction, Book, Member
from utils.helpers import issue_book, return_book, paginate_query, login_required

transaction_bp = Blueprint('transaction', __name__)


def librarian_required(f):
    """Decorator to check if user is librarian"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if session.get('user_type') != 'librarian':
            flash('Unauthorized access', 'error')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function


@transaction_bp.route('/issue', methods=['GET', 'POST'])
@login_required
def issue_book_page():
    """Issue book to a member.
    
    Librarians can issue books for any active member. Members can issue an
    available book to themselves from catalogue and recommendation pages.
    """
    if request.method == 'POST':
        if session.get('user_type') == 'librarian':
            member_id = request.form.get('member_id', type=int)
        elif session.get('user_type') == 'member':
            member_id = session.get('user_id')
        else:
            flash('Unauthorized access', 'error')
            return redirect(url_for('auth.login'))
        
        book_id = request.form.get('book_id', type=int)
        
        success, message, transaction = issue_book(member_id, book_id)
        
        if success:
            flash(message, 'success')
            if session.get('user_type') == 'member':
                return redirect(url_for('dashboard.member_dashboard'))
            return redirect(url_for('transaction.view_transactions'))
        else:
            flash(message, 'error')
            if session.get('user_type') == 'member':
                return redirect(request.referrer or url_for('catalogue.view_books'))
    
    if session.get('user_type') != 'librarian':
        flash('Only librarians can open the issue-book form', 'error')
        return redirect(url_for('catalogue.view_books'))
    
    members = Member.query.filter_by(is_active=True).order_by(Member.name).all()
    books = Book.query.filter_by(is_active=True).order_by(Book.title).all()
    
    return render_template(
        'transaction/issue_book.html',
        members=members,
        books=books
    )


@transaction_bp.route('/return/<int:transaction_id>', methods=['GET', 'POST'])
@login_required
def return_book_page(transaction_id):
    """Return book (Librarian or member)"""
    transaction = Transaction.query.join(Member).filter(
        Transaction.id == transaction_id,
        Member.is_active == True
    ).first_or_404()
    
    if session.get('user_type') == 'member' and transaction.member_id != session.get('user_id'):
        flash('Unauthorized access', 'error')
        return redirect(url_for('auth.login'))
    
    if transaction.is_returned:
        flash('This book has already been returned', 'error')
        return redirect(url_for('transaction.view_transactions') if session.get('user_type') == 'librarian' else url_for('dashboard.member_dashboard'))
    
    if request.method == 'POST':
        success, message, fine_amount = return_book(transaction_id)
        
        if success:
            if fine_amount > 0:
                flash(f'{message} Fine charged: Rs.{fine_amount}', 'success')
            else:
                flash(f'{message} No fine charged!', 'success')
            if session.get('user_type') == 'member':
                return redirect(url_for('dashboard.member_dashboard'))
            return redirect(url_for('transaction.view_transactions'))
        else:
            flash(message, 'error')
    
    return render_template('transaction/return_book.html', transaction=transaction)


@transaction_bp.route('/transactions', methods=['GET'])
@librarian_required
def view_transactions():
    """View all transactions"""
    page = request.args.get('page', 1, type=int)
    filter_type = request.args.get('filter', 'all')
    
    query = Transaction.query.join(Member).filter(
        Member.is_active == True
    ).order_by(Transaction.issue_date.desc())
    
    if filter_type == 'active':
        query = query.filter_by(return_date=None)
    elif filter_type == 'returned':
        query = query.filter_by(is_returned=True)
    elif filter_type == 'overdue':
        # Will filter in Python due to complex logic
        pass
    
    paginated = paginate_query(query, page)
    
    # Filter overdue if needed
    if filter_type == 'overdue':
        overdue = []
        for t in paginated['items']:
            if t.is_overdue():
                overdue.append(t)
        paginated['items'] = overdue
    
    return render_template(
        'transaction/transactions.html',
        transactions=paginated['items'],
        pagination=paginated,
        filter_type=filter_type
    )


@transaction_bp.route('/member/<int:member_id>/transactions')
@login_required
def member_transactions(member_id):
    """View transactions for a specific member"""
    member = Member.query.filter_by(id=member_id, is_active=True).first_or_404()
    if session.get('user_type') == 'member' and session.get('user_id') != member_id:
        flash('Unauthorized access', 'error')
        return redirect(url_for('auth.login'))
    
    page = request.args.get('page', 1, type=int)
    
    query = Transaction.query.filter(
        Transaction.member_id == member_id
    ).order_by(Transaction.issue_date.desc())
    paginated = paginate_query(query, page)
    
    return render_template(
        'transaction/member_transactions.html',
        member=member,
        transactions=paginated['items'],
        pagination=paginated
    )


@transaction_bp.route('/api/member-search')
def api_member_search():
    """API endpoint for member search (AJAX)"""
    query = request.args.get('q', '').strip()
    
    if not query or len(query) < 2:
        return jsonify([])
    
    members = Member.query.filter(
        db.or_(
            Member.name.ilike(f'%{query}%'),
            Member.email.ilike(f'%{query}%')
        ),
        Member.is_active == True
    ).limit(10).all()
    
    results = [{
        'id': member.id,
        'name': member.name,
        'email': member.email,
        'role': member.role
    } for member in members]
    
    return jsonify(results)


@transaction_bp.route('/api/book-search')
def api_book_search():
    """API endpoint for book search (AJAX)"""
    query = request.args.get('q', '').strip()
    
    if not query or len(query) < 2:
        return jsonify([])
    
    books = Book.query.filter(
        db.or_(
            Book.title.ilike(f'%{query}%'),
            Book.author.ilike(f'%{query}%'),
            Book.isbn.ilike(f'%{query}%')
        ),
        Book.is_active == True
    ).limit(10).all()
    
    results = [{
        'id': book.id,
        'title': book.title,
        'author': book.author,
        'isbn': book.isbn,
        'available': book.quantity_available
    } for book in books]
    
    return jsonify(results)
