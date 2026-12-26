"""ORM mappings over the schema declared in tables.py."""

from sqlalchemy.orm import relationship

from app.db.base import Base
from app.models import tables as schema

T = Base.metadata.tables


class Person(Base):
    __table__ = T["persons"]


class Employee(Base):
    __table__ = T["employees"]
    person = relationship(Person)


class Permission(Base):
    __table__ = T["permissions"]


class Role(Base):
    __table__ = T["roles"]


class User(Base):
    __table__ = T["users"]
    roles = relationship(Role, secondary=T["user_roles"], viewonly=True)


__all__ = ["T", "Person", "Employee", "Permission", "Role", "User", "schema"]
