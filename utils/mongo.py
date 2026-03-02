from pymongo import MongoClient, errors

def get_mongo_client():
    try:
        client = MongoClient('mongodb://localhost:27017/', serverSelectionTimeoutMS=5000)
        client.admin.command('ismaster')
        print("[DEBUG] Connected to MongoDB successfully.")
        return client
    except errors.ServerSelectionTimeoutError as err:
        print(f"[ERROR] MongoDB connection failed: {err}")
        raise ConnectionError("Could not connect to MongoDB. Please check your connection.")
