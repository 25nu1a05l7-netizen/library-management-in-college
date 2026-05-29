"""
SQLAlchemy models for the College Library Management System
"""
from datetime import datetime, timedelta
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import func

db = SQLAlchemy()

class Member(db.Model):
    """Model for library members (Students/Faculty)"""
    __tablename__ = 'members'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    phone = db.Column(db.String(20))
    role = db.Column(db.String(50), nullable=False)  # Student, Faculty
    course = db.Column(db.String(100))
    year = db.Column(db.Integer)
    department = db.Column(db.String(100))
    password_hash = db.Column(db.String(255))
    fine_balance = db.Column(db.Float, default=0.0)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    transactions = db.relationship('Transaction', backref='member', lazy=True, cascade='all, delete-orphan')
    reservations = db.relationship('Reservation', backref='member', lazy=True, cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Member {self.name}>'
    
    def get_active_books_count(self):
        """Get count of currently issued books"""
        return Transaction.query.filter_by(
            member_id=self.id,
            return_date=None
        ).count()
    
    def get_borrowing_history(self):
        """Get last 5 borrowed books"""
        return Transaction.query.filter_by(member_id=self.id).order_by(
            Transaction.issue_date.desc()
        ).limit(5).all()


class Book(db.Model):
    """Model for books in the library"""
    __tablename__ = 'books'
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    author = db.Column(db.String(120), nullable=False)
    isbn = db.Column(db.String(20), unique=True, nullable=False)
    genre = db.Column(db.String(50), nullable=False)
    publication_year = db.Column(db.Integer)
    edition = db.Column(db.String(50))
    quantity_total = db.Column(db.Integer, default=1)
    quantity_available = db.Column(db.Integer, default=1)
    description = db.Column(db.Text)
    tags = db.Column(db.String(200))  # Comma-separated tags for recommendation
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    transactions = db.relationship('Transaction', backref='book', lazy=True, cascade='all, delete-orphan')
    reservations = db.relationship('Reservation', backref='book', lazy=True, cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Book {self.title}>'
    
    def is_available(self):
        """Check if book is available"""
        return self.quantity_available > 0
    
    def get_reservation_count(self):
        """Get number of pending reservations"""
        return Reservation.query.join(Member).filter(
            Reservation.book_id == self.id,
            Reservation.status == 'pending',
            Member.is_active == True
        ).count()


class Transaction(db.Model):
    """Model for book transactions (Issue/Return)"""
    __tablename__ = 'transactions'
    
    id = db.Column(db.Integer, primary_key=True)
    member_id = db.Column(db.Integer, db.ForeignKey('members.id'), nullable=False)
    book_id = db.Column(db.Integer, db.ForeignKey('books.id'), nullable=False)
    issue_date = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    due_date = db.Column(db.DateTime, nullable=False)
    return_date = db.Column(db.DateTime)
    fine_amount = db.Column(db.Float, default=0.0)
    is_returned = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<Transaction {self.id}: {self.member_id} -> {self.book_id}>'
    
    def calculate_fine(self):
        """Calculate fine based on overdue days"""
        from config import Config
        
        if self.is_returned and self.return_date:
            return_date = self.return_date
        else:
            return_date = datetime.utcnow()
        
        if return_date > self.due_date:
            overdue_days = (return_date - self.due_date).days
            self.fine_amount = overdue_days * Config.FINE_PER_DAY
            return self.fine_amount
        
        return 0.0
    
    def is_overdue(self):
        """Check if transaction is overdue"""
        if self.is_returned:
            return False
        return datetime.utcnow() > self.due_date
    
    def get_overdue_days(self):
        """Get number of overdue days"""
        if self.is_returned or datetime.utcnow() <= self.due_date:
            return 0
        return (datetime.utcnow() - self.due_date).days


class Reservation(db.Model):
    """Model for book reservations"""
    __tablename__ = 'reservations'
    
    id = db.Column(db.Integer, primary_key=True)
    member_id = db.Column(db.Integer, db.ForeignKey('members.id'), nullable=False)
    book_id = db.Column(db.Integer, db.ForeignKey('books.id'), nullable=False)
    reservation_date = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), default='pending')  # pending, notified, cancelled
    expiry_date = db.Column(db.DateTime, default=lambda: datetime.utcnow() + timedelta(days=7))
    notified_date = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<Reservation {self.id}: {self.member_id} -> {self.book_id}>'
    
    def is_expired(self):
        """Check if reservation has expired"""
        return datetime.utcnow() > self.expiry_date


class Fine(db.Model):
    """Model to track fine transactions"""
    __tablename__ = 'fines'
    
    id = db.Column(db.Integer, primary_key=True)
    member_id = db.Column(db.Integer, db.ForeignKey('members.id'), nullable=False)
    transaction_id = db.Column(db.Integer, db.ForeignKey('transactions.id'), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    paid = db.Column(db.Float, default=0.0)
    reason = db.Column(db.String(200))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<Fine {self.id}: {self.amount}>'
