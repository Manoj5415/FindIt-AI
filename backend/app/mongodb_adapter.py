"""MongoDB adapter that mimics the SQLAlchemy Session/Query API used by routers.

Usage:
    db = get_db()  # returns MongoSession when FINDIT_DATABASE_TYPE=mongodb
    user = db.query(User).filter(User.email == "a@b.c").first()
    db.add(obj); db.commit()
"""
from bson import ObjectId
from pymongo import ASCENDING, DESCENDING
from .config import settings


class _MongoQuery:
    """Mimics SQLAlchemy Query object."""

    def __init__(self, collection, model_class):
        self._collection = collection
        self._model = model_class
        self._query = {}
        self._sort = None
        self._limit = None

    def filter(self, *criterions):
        for crit in criterions:
            field, op, val = _parse_criterion(crit)
            if op == "==":
                self._query[field] = val
            elif op == "!=":
                self._query[field] = {"$ne": val}
            elif op == "in":
                self._query[field] = {"$in": val}
            elif op == "like":
                self._query[field] = {"$regex": val, "$options": "i"}
        return self

    def filter_by(self, **kwargs):
        self._query.update(kwargs)
        return self

    def first(self):
        doc = self._collection.find_one(self._query)
        return _doc_to_model(doc, self._model) if doc else None

    def all(self):
        cursor = self._collection.find(self._query)
        if self._sort:
            cursor = cursor.sort(self._sort)
        if self._limit:
            cursor = cursor.limit(self._limit)
        return [_doc_to_model(d, self._model) for d in cursor]

    def count(self):
        return self._collection.count_documents(self._query)

    def order_by(self, *args):
        for arg in args:
            # arg is like Model.created_at.desc() or Model.created_at.asc()
            field = _extract_field(arg)
            direction = DESCENDING if "desc" in str(arg).lower() else ASCENDING
            self._sort = [(field, direction)]
        return self

    def limit(self, n):
        self._limit = n
        return self

    def delete(self):
        return self._collection.delete_many(self._query)

    def update(self, values):
        # values is a dict like {"is_read": True}
        return self._collection.update_many(self._query, {"$set": values})


class MongoSession:
    """Mimics SQLAlchemy Session API but talks to MongoDB."""

    def __init__(self, database):
        self._db = database

    def query(self, model_class):
        collection_name = model_class.__tablename__
        return _MongoQuery(self._db[collection_name], model_class)

    def get(self, model_class, id_val):
        collection_name = model_class.__tablename__
        doc = self._db[collection_name].find_one({"_id": ObjectId(str(id_val))})
        return _doc_to_model(doc, model_class) if doc else None

    def add(self, obj):
        collection_name = obj.__tablename__
        doc = {k: v for k, v in vars(obj).items() if not k.startswith("_sa_")}
        # Handle id
        obj_id = getattr(obj, "id", None)
        if obj_id:
            doc["_id"] = ObjectId(str(obj_id)) if not isinstance(obj_id, ObjectId) else obj_id
        result = self._db[collection_name].insert_one(doc)
        obj.id = str(result.inserted_id)

    def commit(self):
        pass  # MongoDB writes are immediate

    def refresh(self, obj):
        pass  # Not needed

    def delete(self, obj):
        collection_name = obj.__tablename__
        obj_id = getattr(obj, "id", None)
        self._db[collection_name].delete_one({"_id": ObjectId(str(obj_id))})


def _doc_to_model(doc, model_class):
    """Convert a MongoDB document dict into a model-like object with attributes."""
    if doc is None:
        return None
    doc = dict(doc)
    doc.pop("_id", None)
    # Create a simple namespace object
    obj = model_class.__new__(model_class)
    for k, v in doc.items():
        setattr(obj, k, v)
    # Ensure id is a string
    if "id" not in doc and "_id" in doc:
        obj.id = str(doc["_id"])
    return obj


def _parse_criterion(crit):
    """Parse a SQLAlchemy BinaryExpression into (field, op, value).

    Handles: Model.field == value, Model.field != value, Model.field.in_(list)
    """
    left = crit.left
    right = crit.right
    field = left.name
    op = crit.operator.__name__ if hasattr(crit.operator, "__name__") else str(crit.operator)

    # Extract value
    if hasattr(right, "value"):
        val = right.value
    elif hasattr(right, "clauses"):
        # in_([...])
        val = [c.value for c in right.clauses]
    else:
        val = str(right)

    # Map operator names
    if op in ("eq", "__eq__"):
        op = "=="
    elif op in ("ne", "__ne__"):
        op = "!="
    elif op in ("in_op", "__in__"):
        op = "in"

    return field, op, val


def _extract_field(arg):
    """Extract field name from something like Model.created_at.desc()."""
    s = str(arg)
    if "." in s:
        return s.split(".")[-2]  # e.g. "created_at" from "User.created_at.desc()"
    return s
