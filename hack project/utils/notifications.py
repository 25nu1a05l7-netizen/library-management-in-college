"""Notification utilities for the library system"""
from datetime import datetime
from models import db, Member, Book, Transaction, Reservation


def send_email_notification(member_email, subject, message):
    """
    Mock email notification (simulated)
    In production, use Flask-Mail or similar
    """
    print(f"\n{'='*60}")
    print(f"EMAIL NOTIFICATION")
    print(f"{'='*60}")
    print(f"To: {member_email}")
    print(f"Subject: {subject}")
    print(f"Message: {message}")
    print(f"Sent at: {datetime.utcnow()}")
    print(f"{'='*60}\n")
    
    return True


def send_sms_notification(phone, message):
    """
    Mock SMS notification (simulated WhatsApp-style)
    In production, use Twilio or similar
    """
    print(f"\n{'='*60}")
    print(f"SMS/WHATSAPP NOTIFICATION")
    print(f"{'='*60}")
    print(f"To: {phone}")
    print(f"Message: {message}")
    print(f"Sent at: {datetime.utcnow()}")
    print(f"{'='*60}\n")
    
    return True


def notify_book_available(reservation):
    """Notify member when reserved book becomes available"""
    member = Member.query.get(reservation.member_id)
    book = Book.query.get(reservation.book_id)
    
    if not member or not book:
        return False
    
    subject = f"Your Reserved Book is Now Available! 📚"
    message = f"""
Hello {member.name},

Great news! The book "{book.title}" by {book.author} that you reserved is now available!

Please visit the library within 7 days to collect it.

ISBN: {book.isbn}
Genre: {book.genre}

Thank you for using our Library Management System!
"""
    
    if member.email:
        send_email_notification(member.email, subject, message)
    
    if member.phone:
        sms_message = f"Your reserved book '{book.title}' is now available! Please collect it within 7 days."
        send_sms_notification(member.phone, sms_message)
    
    reservation.status = 'notified'
    reservation.notified_date = datetime.utcnow()
    db.session.commit()
    
    return True


def notify_overdue_book(transaction):
    """Notify member about overdue book"""
    member = Member.query.get(transaction.member_id)
    book = Book.query.get(transaction.book_id)
    
    if not member or not book or transaction.is_returned:
        return False
    
    overdue_days = transaction.get_overdue_days()
    fine_amount = overdue_days * 2  # Rs.2 per day
    
    subject = f"Reminder: Book Return Overdue ⏰"
    message = f"""
Hello {member.name},

We noticed that you haven't returned the following book yet:

Title: {book.title}
Author: {book.author}
Due Date: {transaction.due_date.strftime('%d-%m-%Y')}
Days Overdue: {overdue_days}
Fine Amount: Rs.{fine_amount}

Please return the book at your earliest convenience to avoid additional fine.

Thank you!
"""
    
    if member.email:
        send_email_notification(member.email, subject, message)
    
    if member.phone:
        sms_message = f"Reminder: Book '{book.title}' is {overdue_days} days overdue. Fine: Rs.{fine_amount}. Please return ASAP."
        send_sms_notification(member.phone, sms_message)
    
    return True


def notify_book_issued(transaction):
    """Send confirmation when book is issued"""
    member = Member.query.get(transaction.member_id)
    book = Book.query.get(transaction.book_id)
    
    if not member or not book:
        return False
    
    subject = f"Book Issued Successfully ✅"
    message = f"""
Hello {member.name},

Your book has been successfully issued!

Book Details:
- Title: {book.title}
- Author: {book.author}
- ISBN: {book.isbn}
- Genre: {book.genre}

Issue Date: {transaction.issue_date.strftime('%d-%m-%Y')}
Due Date: {transaction.due_date.strftime('%d-%m-%Y')}
Duration: 14 days

Please return the book on or before the due date to avoid fine charges.

Thank you for using our Library Management System!
"""
    
    if member.email:
        send_email_notification(member.email, subject, message)
    
    return True


def notify_book_returned(transaction):
    """Send confirmation when book is returned"""
    member = Member.query.get(transaction.member_id)
    book = Book.query.get(transaction.book_id)
    
    if not member or not book:
        return False
    
    subject = f"Book Returned Successfully ✅"
    message = f"""
Hello {member.name},

Your book return has been processed!

Book Details:
- Title: {book.title}
- Author: {book.author}

Returned Date: {datetime.utcnow().strftime('%d-%m-%Y')}
"""
    
    if transaction.fine_amount > 0:
        message += f"\nFine Amount: Rs.{transaction.fine_amount}"
    else:
        message += f"\nNo fine charges! Thank you for returning on time."
    
    message += "\n\nThank you for using our Library Management System!"
    
    if member.email:
        send_email_notification(member.email, subject, message)
    
    return True


def notify_new_member(member):
    """Welcome notification for new member"""
    subject = "Welcome to Our Library! 📚"
    message = f"""
Hello {member.name},

Welcome to the College Library Management System!

Your account has been successfully created with the following details:

Member ID: LIB{member.id:05d}
Role: {member.role}
Department: {member.department}

You can now:
✓ Browse our catalogue
✓ Issue books (Max 3 at a time)
✓ Reserve unavailable books
✓ View recommendations
✓ Check your fine balance

Login to your account and explore our collection!

Thank you for joining our library community!
"""
    
    if member.email:
        send_email_notification(member.email, subject, message)
    
    return True


def send_fine_payment_reminder(member):
    """Send reminder for pending fine balance"""
    if member.fine_balance <= 0:
        return False
    
    subject = f"Payment Reminder: Outstanding Fine Rs.{member.fine_balance} ⏰"
    message = f"""
Hello {member.name},

We have a pending fine balance on your account:

Outstanding Fine: Rs.{member.fine_balance}

Please settle this amount at the library office to avoid suspension of library privileges.

Thank you!
"""
    
    if member.email:
        send_email_notification(member.email, subject, message)
    
    if member.phone:
        sms_message = f"You have an outstanding fine of Rs.{member.fine_balance}. Please settle at library office."
        send_sms_notification(member.phone, sms_message)
    
    return True
