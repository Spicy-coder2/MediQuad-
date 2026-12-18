"""MongoDB client lifecycle and collection access."""
from pymongo import MongoClient


class MongoDatabase:
    def __init__(self, uri: str, database_name: str):
        self.client = MongoClient(uri, serverSelectionTimeoutMS=5000)
        self.db = self.client[database_name]

    def init_app(self, app):
        """Register clean-up with Flask; connection is lazy until first operation."""
        app.extensions["mongo_client"] = self.client
        app.teardown_appcontext(self._teardown)

    def _teardown(self, _exception=None):
        # Do not close the shared client after each request. PyMongo clients are
        # thread-safe and intended to be reused for the application lifetime.
        return None

    def ping(self):
        self.client.admin.command("ping")
        return True

    def close(self):
        self.client.close()
