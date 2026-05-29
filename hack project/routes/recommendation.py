"""Book recommendation routes"""
from flask import Blueprint, render_template, session, redirect, url_for, flash
from functools import wraps
from models import db, Member, Transaction
from utils.recommendations import (
    recommend_books_for_member,
    get_similar_books,
    get_top_borrowed_books,
    get_top_readers
)
from utils.helpers import get_session_user

recommendation_bp = Blueprint('recommendation', __name__)


def login_required(f):
    """Decorator to check if user is logged in"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function


@recommendation_bp.route('/recommendations/for-you')
@login_required
def recommendations_for_you():
    """Get personalized recommendations for member"""
    if session.get('user_type') != 'member':
        flash('Only members can view personalized recommendations', 'error')
        return redirect(url_for('dashboard.librarian_dashboard'))
    
    member = get_session_user()
    if not member:
        session.clear()
        return redirect(url_for('auth.login'))
    
    # Check if member has borrowed any books
    borrowing_history = member.get_borrowing_history()
    
    if not borrowing_history:
        flash('Start borrowing books to get personalized recommendations!', 'info')
        recommendations = []
    else:
        recommendations = recommend_books_for_member(member.id, limit=5)
    
    return render_template(
        'recommendation/recommendations.html',
        recommendations=recommendations,
        has_history=len(borrowing_history) > 0
    )


@recommendation_bp.route('/recommendations/similar/<int:book_id>')
def similar_books(book_id):
    """Get books similar to the given book"""
    from models import Book
    
    book = Book.query.get_or_404(book_id)
    similar = get_similar_books(book_id, limit=5)
    
    return render_template(
        'recommendation/similar_books.html',
        main_book=book,
        similar_books=similar
    )


@recommendation_bp.route('/recommendations/trending')
def trending_books():
    """Get trending/most borrowed books"""
    trending = get_top_borrowed_books(limit=10)
    
    return render_template(
        'recommendation/trending_books.html',
        trending_books=trending
    )


@recommendation_bp.route('/recommendations/top-readers')
def top_readers():
    """Get leaderboard of top readers"""
    readers = get_top_readers(limit=20)
    
    return render_template(
        'recommendation/top_readers.html',
        top_readers=readers
    )
