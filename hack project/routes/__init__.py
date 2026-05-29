"""Routes package - Register all blueprints"""
from routes.auth import auth_bp
from routes.dashboard import dashboard_bp
from routes.catalogue import catalogue_bp
from routes.transaction import transaction_bp
from routes.member import member_bp
from routes.recommendation import recommendation_bp
from routes.reservation import reservation_bp
from routes.reports import reports_bp


def register_blueprints(app):
    """Register all blueprints with the app"""
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(dashboard_bp, url_prefix='/')
    app.register_blueprint(catalogue_bp, url_prefix='/catalogue')
    app.register_blueprint(transaction_bp, url_prefix='/transaction')
    app.register_blueprint(member_bp, url_prefix='/member')
    app.register_blueprint(recommendation_bp, url_prefix='/recommendation')
    app.register_blueprint(reservation_bp, url_prefix='/reservation')
    app.register_blueprint(reports_bp, url_prefix='/')
