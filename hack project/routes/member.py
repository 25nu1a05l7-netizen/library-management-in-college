"""Member management routes"""
from flask import Blueprint, render_template, request, session, redirect, url_for, flash
from functools import wraps
from models import db, Member, Transaction
from utils.helpers import paginate_query

member_bp = Blueprint('member', __name__)


def librarian_required(f):
    """Decorator to check if user is librarian"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if session.get('user_type') != 'librarian':
            flash('Unauthorized access', 'error')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function


@member_bp.route('/members', methods=['GET'])
@librarian_required
def view_members():
    """View all members"""
    page = request.args.get('page', 1, type=int)
    search_query = request.args.get('search', '').strip()
    
    if search_query:
        query = Member.query.filter(
            db.or_(
                Member.name.ilike(f'%{search_query}%'),
                Member.email.ilike(f'%{search_query}%'),
                Member.department.ilike(f'%{search_query}%')
            ),
            Member.is_active == True
        ).order_by(Member.name)
    else:
        query = Member.query.filter_by(is_active=True).order_by(Member.name)
    
    paginated = paginate_query(query, page)
    
    return render_template(
        'member/members.html',
        members=paginated['items'],
        pagination=paginated,
        search_query=search_query
    )


@member_bp.route('/members/<int:member_id>', methods=['GET'])
def view_member_profile(member_id):
    """View member profile and statistics"""
    member = Member.query.filter_by(id=member_id, is_active=True).first_or_404()
    
    # Get member stats
    total_books = Transaction.query.filter_by(member_id=member_id).count()
    active_books = Transaction.query.filter_by(member_id=member_id, return_date=None).count()
    completed_books = Transaction.query.filter_by(member_id=member_id, is_returned=True).count()
    
    # Get overdue books
    overdue_books = []
    for t in Transaction.query.filter_by(member_id=member_id, return_date=None).all():
        if t.is_overdue():
            overdue_books.append(t)
    
    # Get recent transactions
    recent_transactions = Transaction.query.filter_by(
        member_id=member_id
    ).order_by(Transaction.issue_date.desc()).limit(5).all()
    
    stats = {
        'total_books': total_books,
        'active_books': active_books,
        'completed_books': completed_books,
        'overdue_books': len(overdue_books),
        'fine_balance': member.fine_balance
    }
    
    return render_template(
        'member/member_profile.html',
        member=member,
        stats=stats,
        recent_transactions=recent_transactions,
        overdue_books=overdue_books
    )


@member_bp.route('/members/add', methods=['GET', 'POST'])
@librarian_required
def add_member():
    """Add new member (Librarian only)"""
    if request.method == 'POST':
        try:
            name = request.form.get('name', '').strip()
            email = request.form.get('email', '').strip()
            phone = request.form.get('phone', '').strip()
            role = request.form.get('role', '').strip()
            course = request.form.get('course', '').strip()
            year = request.form.get('year', type=int)
            department = request.form.get('department', '').strip()
            
            # Validation
            if not name or not email or not role or not department:
                flash('Please fill all required fields', 'error')
                return redirect(url_for('member.add_member'))
            
            # Check if email already exists
            if Member.query.filter_by(email=email).first():
                flash('Email already registered', 'error')
                return redirect(url_for('member.add_member'))
            
            # Create new member
            new_member = Member(
                name=name,
                email=email,
                phone=phone,
                role=role,
                course=course,
                year=year,
                department=department,
                fine_balance=0.0
            )
            
            db.session.add(new_member)
            db.session.commit()
            
            flash(f'Member "{name}" added successfully!', 'success')
            return redirect(url_for('member.view_members'))
        
        except Exception as e:
            db.session.rollback()
            flash(f'Error adding member: {str(e)}', 'error')
    
    return render_template('member/add_member.html')


@member_bp.route('/members/<int:member_id>/edit', methods=['GET', 'POST'])
@librarian_required
def edit_member(member_id):
    """Edit member details (Librarian only)"""
    member = Member.query.filter_by(id=member_id, is_active=True).first_or_404()
    
    if request.method == 'POST':
        try:
            member.name = request.form.get('name', '').strip() or member.name
            member.phone = request.form.get('phone', '').strip()
            member.role = request.form.get('role', '').strip() or member.role
            member.course = request.form.get('course', '').strip()
            member.year = request.form.get('year', type=int) or member.year
            member.department = request.form.get('department', '').strip() or member.department
            
            db.session.commit()
            flash('Member updated successfully!', 'success')
            return redirect(url_for('member.view_member_profile', member_id=member.id))
        
        except Exception as e:
            db.session.rollback()
            flash(f'Error updating member: {str(e)}', 'error')
    
    return render_template('member/edit_member.html', member=member)


@member_bp.route('/members/<int:member_id>/fine/waive', methods=['POST'])
@librarian_required
def waive_fine(member_id):
    """Waive fine for a member (Librarian only)"""
    member = Member.query.filter_by(id=member_id, is_active=True).first_or_404()
    
    try:
        amount = request.form.get('amount', type=float, default=member.fine_balance)
        
        if amount <= 0 or amount > member.fine_balance:
            flash('Invalid amount', 'error')
            return redirect(url_for('member.view_member_profile', member_id=member_id))
        
        member.fine_balance -= amount
        db.session.commit()
        
        flash(f'Fine of Rs.{amount} waived successfully!', 'success')
        return redirect(url_for('member.view_member_profile', member_id=member_id))
    
    except Exception as e:
        db.session.rollback()
        flash(f'Error waiving fine: {str(e)}', 'error')
        return redirect(url_for('member.view_member_profile', member_id=member_id))


@member_bp.route('/members/<int:member_id>/deactivate', methods=['POST'])
@librarian_required
def deactivate_member(member_id):
    """Deactivate member (Librarian only)"""
    member = Member.query.filter_by(id=member_id, is_active=True).first_or_404()
    
    try:
        member.is_active = False
        db.session.commit()
        
        flash(f'Member "{member.name}" deactivated successfully!', 'success')
        return redirect(url_for('member.view_members'))
    
    except Exception as e:
        db.session.rollback()
        flash(f'Error deactivating member: {str(e)}', 'error')
        return redirect(url_for('member.view_member_profile', member_id=member_id))
