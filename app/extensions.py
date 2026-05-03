from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    create_engine,
)
from sqlalchemy.orm import declarative_base, relationship, scoped_session, sessionmaker


class Database:
    def __init__(self):
        self.Model = declarative_base()
        self.Column = Column
        self.Integer = Integer
        self.String = String
        self.DateTime = DateTime
        self.Boolean = Boolean
        self.Numeric = Numeric
        self.ForeignKey = ForeignKey
        self.UniqueConstraint = UniqueConstraint
        self.relationship = relationship
        self.session = None
        self.engine = None

    def init_app(self, app):
        self.engine = create_engine(app.config["SQLALCHEMY_DATABASE_URI"], future=True)
        factory = scoped_session(sessionmaker(bind=self.engine, autoflush=False))
        self.session = factory
        self.Model.query = factory.query_property()

        @app.teardown_appcontext
        def cleanup(exception=None):
            factory.remove()

    def create_all(self):
        self.Model.metadata.create_all(self.engine)

    def drop_all(self):
        self.Model.metadata.drop_all(self.engine)


db = Database()
