"""Sample data initialization for testing"""
from datetime import datetime, timedelta
from models import db, Member, Book, Transaction, Reservation


def initialize_sample_data():
    """Initialize sample data for the library system"""
    
    # Check if data already exists
    if Member.query.first() is not None:
        return  # Data already initialized
    
    print("\n" + "="*60)
    print("Initializing sample data...")
    print("="*60 + "\n")
    
    # Sample members
    members_data = [
        {
            'name': 'Arjun Kumar',
            'email': 'arjun.kumar@college.edu',
            'phone': '9876543210',
            'role': 'Student',
            'course': 'B.Tech CSE',
            'year': 3,
            'department': 'Computer Science'
        },
        {
            'name': 'Priya Sharma',
            'email': 'priya.sharma@college.edu',
            'phone': '9876543211',
            'role': 'Student',
            'course': 'B.Tech ECE',
            'year': 2,
            'department': 'Electronics'
        },
        {
            'name': 'Rahul Patel',
            'email': 'rahul.patel@college.edu',
            'phone': '9876543212',
            'role': 'Faculty',
            'course': '',
            'year': None,
            'department': 'Computer Science'
        },
        {
            'name': 'Neha Singh',
            'email': 'neha.singh@college.edu',
            'phone': '9876543213',
            'role': 'Student',
            'course': 'B.Tech Mechanical',
            'year': 4,
            'department': 'Mechanical'
        },
        {
            'name': 'Amit Verma',
            'email': 'amit.verma@college.edu',
            'phone': '9876543214',
            'role': 'Faculty',
            'course': '',
            'year': None,
            'department': 'Electronics'
        }
    ]
    
    members = []
    for member_data in members_data:
        member = Member(**member_data)
        members.append(member)
        db.session.add(member)
    
    db.session.commit()
    print(f"✓ Created {len(members)} sample members")
    
    # Sample books
    books_data = [
        {
            'title': 'Python Programming',
            'author': 'Mark Summerfield',
            'isbn': '978-0201379623',
            'genre': 'Programming',
            'publication_year': 2020,
            'edition': '3rd',
            'quantity_total': 3,
            'quantity_available': 2,
            'description': 'Comprehensive guide to Python programming',
            'tags': 'python, programming, coding'
        },
        {
            'title': 'Clean Code',
            'author': 'Robert C. Martin',
            'isbn': '978-0132350884',
            'genre': 'Programming',
            'publication_year': 2008,
            'edition': '1st',
            'quantity_total': 2,
            'quantity_available': 1,
            'description': 'A handbook of agile software craftsmanship',
            'tags': 'programming, best practices, coding'
        },
        {
            'title': 'The Pragmatic Programmer',
            'author': 'David Thomas',
            'isbn': '978-0135957059',
            'genre': 'Programming',
            'publication_year': 2019,
            'edition': '2nd',
            'quantity_total': 2,
            'quantity_available': 0,
            'description': 'Your journey to mastery in software development',
            'tags': 'programming, best practices'
        },
        {
            'title': 'Data Science Handbook',
            'author': 'Jake VanderPlas',
            'isbn': '978-1491912058',
            'genre': 'Data Science',
            'publication_year': 2016,
            'edition': '1st',
            'quantity_total': 2,
            'quantity_available': 2,
            'description': 'Tools and techniques for data analysis',
            'tags': 'data science, machine learning'
        },
        {
            'title': 'Machine Learning Basics',
            'author': 'Andrew Ng',
            'isbn': '978-1492032632',
            'genre': 'Data Science',
            'publication_year': 2021,
            'edition': '1st',
            'quantity_total': 1,
            'quantity_available': 1,
            'description': 'Introduction to machine learning',
            'tags': 'machine learning, ai, data science'
        },
        {
            'title': 'Sapiens',
            'author': 'Yuval Noah Harari',
            'isbn': '978-0062316097',
            'genre': 'History',
            'publication_year': 2014,
            'edition': '1st',
            'quantity_total': 2,
            'quantity_available': 1,
            'description': 'A brief history of humankind',
            'tags': 'history, anthropology'
        },
        {
            'title': 'Thinking Fast and Slow',
            'author': 'Daniel Kahneman',
            'isbn': '978-0374533555',
            'genre': 'Psychology',
            'publication_year': 2011,
            'edition': '1st',
            'quantity_total': 2,
            'quantity_available': 1,
            'description': 'Insights into psychology and economics',
            'tags': 'psychology, behavioral economics'
        },
        {
            'title': 'The Design of Everyday Things',
            'author': 'Don Norman',
            'isbn': '978-0465050659',
            'genre': 'Design',
            'publication_year': 2013,
            'edition': '2nd',
            'quantity_total': 1,
            'quantity_available': 1,
            'description': 'Psychology of human-centered design',
            'tags': 'design, user experience, psychology'
        },
        {
            'title': 'Zero to One',
            'author': 'Peter Thiel',
            'isbn': '978-0804139296',
            'genre': 'Business',
            'publication_year': 2014,
            'edition': '1st',
            'quantity_total': 2,
            'quantity_available': 0,
            'description': 'Notes on startups, or how to build the future',
            'tags': 'business, entrepreneurship, startup'
        },
        {
            'title': 'Atomic Habits',
            'author': 'James Clear',
            'isbn': '978-0735211292',
            'genre': 'Self-Help',
            'publication_year': 2018,
            'edition': '1st',
            'quantity_total': 3,
            'quantity_available': 2,
            'description': 'Tiny changes, remarkable results',
            'tags': 'habits, self-improvement, productivity'
        }
    ]
    
    books = []
    for book_data in books_data:
        book = Book(**book_data)
        books.append(book)
        db.session.add(book)
    
    db.session.commit()
    print(f"✓ Created {len(books)} sample books")
    
    # Sample transactions (Issue/Return history)
    now = datetime.utcnow()
    
    transactions_data = [
        {
            'member_id': members[0].id,
            'book_id': books[0].id,
            'issue_date': now - timedelta(days=10),
            'due_date': now - timedelta(days=10) + timedelta(days=14),
            'return_date': now - timedelta(days=2),
            'is_returned': True,
            'fine_amount': 0.0
        },
        {
            'member_id': members[0].id,
            'book_id': books[1].id,
            'issue_date': now - timedelta(days=5),
            'due_date': now - timedelta(days=5) + timedelta(days=14),
            'return_date': None,
            'is_returned': False,
            'fine_amount': 0.0
        },
        {
            'member_id': members[1].id,
            'book_id': books[3].id,
            'issue_date': now - timedelta(days=20),
            'due_date': now - timedelta(days=20) + timedelta(days=14),
            'return_date': now - timedelta(days=3),
            'is_returned': True,
            'fine_amount': 12.0  # 6 days overdue
        },
        {
            'member_id': members[1].id,
            'book_id': books[7].id,
            'issue_date': now - timedelta(days=3),
            'due_date': now - timedelta(days=3) + timedelta(days=14),
            'return_date': None,
            'is_returned': False,
            'fine_amount': 0.0
        },
        {
            'member_id': members[2].id,
            'book_id': books[4].id,
            'issue_date': now - timedelta(days=8),
            'due_date': now - timedelta(days=8) + timedelta(days=14),
            'return_date': None,
            'is_returned': False,
            'fine_amount': 0.0
        },
    ]
    
    for trans_data in transactions_data:
        transaction = Transaction(**trans_data)
        db.session.add(transaction)
    
    db.session.commit()
    print(f"✓ Created {len(transactions_data)} sample transactions")
    
    # Sample reservations
    reservations_data = [
        {
            'member_id': members[3].id,
            'book_id': books[2].id,
            'status': 'pending'
        },
        {
            'member_id': members[4].id,
            'book_id': books[8].id,
            'status': 'pending'
        }
    ]
    
    for res_data in reservations_data:
        reservation = Reservation(**res_data)
        db.session.add(reservation)
    
    db.session.commit()
    print(f"✓ Created {len(reservations_data)} sample reservations")
    
    # Update member fine balance
    members[1].fine_balance = 12.0
    db.session.commit()
    
    print("\n" + "="*60)
    print("Sample data initialization complete!")
    print("="*60)
    print("\n📚 LIBRARIAN LOGIN CREDENTIALS:")
    print("   Username: librarian")
    print("   Password: lib@2024")
    print("\n👤 MEMBER LOGIN:")
    print("   Email: Use any member email from above")
    print("   Password: Use member ID (e.g., 1, 2, 3, etc.)")
    print("\n" + "="*60 + "\n")
