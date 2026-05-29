"""Utility functions for recommendation engine"""
from collections import Counter
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np
from models import db, Book, Transaction, Member


def get_member_borrowing_history(member_id):
    """Get borrowing history for a member"""
    transactions = Transaction.query.filter_by(member_id=member_id).all()
    borrowed_books = [t.book for t in transactions]
    return borrowed_books


def get_most_frequent_genre(member_id):
    """Get most frequently borrowed genre"""
    transactions = Transaction.query.filter_by(member_id=member_id).all()
    if not transactions:
        return None
    
    genres = [t.book.genre for t in transactions if t.book]
    if not genres:
        return None
    
    genre_counter = Counter(genres)
    return genre_counter.most_common(1)[0][0]


def get_most_frequent_author(member_id):
    """Get most frequently borrowed author"""
    transactions = Transaction.query.filter_by(member_id=member_id).all()
    if not transactions:
        return None
    
    authors = [t.book.author for t in transactions if t.book]
    if not authors:
        return None
    
    author_counter = Counter(authors)
    return author_counter.most_common(1)[0][0]


def get_member_borrowed_book_ids(member_id):
    """Get list of books already borrowed by member"""
    transactions = Transaction.query.filter_by(member_id=member_id).all()
    return [t.book_id for t in transactions]


def recommend_books_for_member(member_id, limit=3):
    """
    Generate book recommendations for a member using:
    1. Most frequent genre
    2. Most frequent author
    3. Exclude already borrowed books
    """
    member = Member.query.get(member_id)
    if not member or not member.is_active:
        return []
    
    # Get borrowing preferences
    frequent_genre = get_most_frequent_genre(member_id)
    frequent_author = get_most_frequent_author(member_id)
    borrowed_ids = set(get_member_borrowed_book_ids(member_id))
    
    recommendations = []
    
    # Get available books
    available_books = Book.query.filter(
        Book.is_active == True,
        Book.quantity_available > 0,
        Book.id.notin_(borrowed_ids)
    ).all()
    
    # Score books based on genre and author match
    scored_books = []
    for book in available_books:
        score = 0
        
        # Genre match
        if frequent_genre and book.genre.lower() == frequent_genre.lower():
            score += 2
        
        # Author match
        if frequent_author and book.author.lower() == frequent_author.lower():
            score += 3
        
        if score > 0:
            scored_books.append((book, score))
    
    # Sort by score and get top recommendations
    scored_books.sort(key=lambda x: x[1], reverse=True)
    recommendations = [book for book, score in scored_books[:limit]]
    
    # If not enough recommendations, add available books
    if len(recommendations) < limit:
        for book in available_books:
            if book not in recommendations:
                recommendations.append(book)
                if len(recommendations) >= limit:
                    break
    
    return recommendations[:limit]


def get_similar_books(book_id, limit=3):
    """
    Get similar books using genre and tags (content-based filtering)
    Uses cosine similarity on tags
    """
    book = Book.query.get(book_id)
    if not book:
        return []
    
    # Get all available books except current
    all_books = Book.query.filter(
        Book.is_active == True,
        Book.id != book_id
    ).all()
    
    if not all_books:
        return []
    
    # Create feature vectors from tags and genre
    features = []
    feature_books = []
    
    # Current book feature
    current_feature = f"{book.genre} {book.tags or ''} {book.author}"
    features.append(current_feature)
    
    for b in all_books:
        feature = f"{b.genre} {b.tags or ''} {b.author}"
        features.append(feature)
        feature_books.append(b)
    
    if len(features) < 2:
        return feature_books[:limit]
    
    # Calculate TF-IDF and cosine similarity
    try:
        vectorizer = TfidfVectorizer(analyzer='char', ngram_range=(2, 3))
        tfidf_matrix = vectorizer.fit_transform(features)
        similarities = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:])[0]
        
        # Get top similar books
        top_indices = np.argsort(similarities)[::-1][:limit]
        similar_books = [feature_books[i] for i in top_indices]
        
        return similar_books
    except:
        # Fallback: return by genre match
        genre_matches = [b for b in feature_books if b.genre == book.genre]
        return genre_matches[:limit]


def get_top_borrowed_books(limit=5):
    """Get most borrowed books"""
    borrowed_counts = db.session.query(
        Book,
        db.func.count(Transaction.id).label('borrow_count')
    ).join(Transaction).join(Member).filter(
        Book.is_active == True,
        Member.is_active == True
    ).group_by(Book.id).order_by(
        db.desc('borrow_count')
    ).limit(limit).all()
    
    books = []
    for book, count in borrowed_counts:
        book.borrow_count = count
        books.append(book)
    
    return books


def get_top_readers(limit=5):
    """Get members who borrowed the most books"""
    reader_counts = db.session.query(
        Member,
        db.func.count(Transaction.id).label('borrow_count')
    ).join(Transaction).filter(
        Member.is_active == True
    ).group_by(Member.id).order_by(
        db.desc('borrow_count')
    ).limit(limit).all()
    
    members = []
    for member, count in reader_counts:
        member.borrow_count = count
        members.append(member)
    
    return members
