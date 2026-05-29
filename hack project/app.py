
from flask import Flask, render_template, session
from flask_session import Session
from models import db
from config import config
import os


def create_app(config_name='development'):
    """Create and configure the Flask application"""
    
    app = Flask(__name__)
    
    # Load configuration
    app.config.from_object(config[config_name])
    
    # Initialize database
    db.init_app(app)
    
    # Initialize Flask-Session
    Session(app)
    
    # Register blueprints
    from routes import register_blueprints
    register_blueprints(app)

    # Add convenience aliases for auth routes at the app root
    app.add_url_rule('/login', endpoint='login', view_func=app.view_functions['auth.login'], methods=['GET', 'POST'])
    app.add_url_rule('/register', endpoint='register', view_func=app.view_functions['auth.register'], methods=['GET', 'POST'])
    app.add_url_rule('/logout', endpoint='logout', view_func=app.view_functions['auth.logout'], methods=['GET'])
    
    # Context processors
    @app.context_processor
    def inject_user():
        """Inject user info into templates"""
        return {
            'session': session,
            'is_librarian': session.get('user_type') == 'librarian',
            'is_member': session.get('user_type') == 'member'
        }
    
    # Error handlers
    @app.errorhandler(404)
    def page_not_found(error):
        return render_template('errors/404.html'), 404
    
    @app.errorhandler(403)
    def forbidden(error):
        return render_template('errors/403.html'), 403
    
    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return render_template('errors/500.html'), 500
    
    # Create database tables
    with app.app_context():
        db.create_all()
        ensure_schema_updates()
        # Initialize sample data if empty
        from utils.sample_data import initialize_sample_data
        initialize_sample_data()
    
    return app


def ensure_schema_updates():
    """Apply lightweight schema updates for existing SQLite databases."""
    if db.engine.dialect.name != 'sqlite':
        return
    
    columns = db.session.execute(db.text("PRAGMA table_info(members)")).fetchall()
    column_names = {column[1] for column in columns}
    
    if 'password_hash' not in column_names:
        db.session.execute(db.text("ALTER TABLE members ADD COLUMN password_hash VARCHAR(255)"))
        db.session.commit()


if __name__ == '__main__':
    import sys
    port = 5001
    if len(sys.argv) > 1:
        try:
            port = int(sys.argv[1])
        except:
            pass
    app = create_app('development')
    app.run(debug=True, host='0.0.0.0', port=port)
