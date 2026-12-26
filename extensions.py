
from flask_sqlalchemy import SQLAlchemy
from flask_mail import Mail

# Create one shared database instance
db = SQLAlchemy()
mail = Mail()
