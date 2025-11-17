from config import DATABASE_NAME, MONGODB_USERNAME_DEV, MONGODB_PASSWORD_DEV, ENV
from pymongo.mongo_client import MongoClient
import sys 
import logging 
from bson import ObjectId


# mongo uri
MONGO_DB_ATLAS_DEV_URI = f"mongodb+srv://{MONGODB_USERNAME_DEV}:{MONGODB_PASSWORD_DEV}@cluster0.pxywuda.mongodb.net/?retryWrites=true&w=majority&appName=Cluster0"

#For prod if we need in the future
#MONGO_DB_ATLAS_PROD_URI = f"mongodb+srv://{MONGO_USERNAME}:{MONGO_PASSWORD}@cluster0.xyk7w.mongodb.net/?retryWrites=true&w=majority&appName=Cluster0"

"""
For mongosh in case client does not want cloud mongo for data privacy
can run a mongosh instance with docker image, if needed
"""
#LOCAL_MONGO_URI = "mongodb://localmongodb:27017"


class MongodbManager :
    def __init__(self) :
        try :
            # for dev db
            self.client = MongoClient(MONGO_DB_ATLAS_DEV_URI)

            # for mongosh
            #self.client = MongoClient(MONGO_URI, server_api=ServerApi('1'))

            self.client.admin.command('ping')
            print("Pinged your deployment. You successfully connected to MongoDB!")

        except Exception as e :
            self.client = None
            print(e)

        self.database_name = DATABASE_NAME

    def insert_one(self, document, collection_name, **kwargs):
        try:
            with self.client.start_session(causal_consistency=True) as session:
                collection = self.client.get_database(self.database_name).get_collection(collection_name)
                result = collection.insert_one(document, session=session, **kwargs)
                print("Document inserted successfully.")
                return result

        except Exception as e:
            print(f"An error occurred: {e}")
    
    def insert_many(self, documents, collection_name, **kwargs):
        try:
            with self.client.start_session(causal_consistency=True) as session:
                collection = self.client.get_database(self.database_name).get_collection(collection_name)
                collection.insert_many(documents, session=session, **kwargs)
                print(f"{len(documents)} documents inserted successfully.")

        except Exception as e:
            print(f"An error occurred: {e}")
        
    def find_one(self, document, collection_name, **kwargs):
        try:
            with self.client.start_session() as session:
                collection = self.client.get_database(self.database_name).get_collection(collection_name)
                result = collection.find_one(document, session=session, **kwargs)
                
        except Exception as e:
            print(f"An error occurred: {e}")
            result = None

        return result
    
    def find(self, document, collection_name, **kwargs):
        try:
            with self.client.start_session() as session:
                collection = self.client.get_database(self.database_name).get_collection(collection_name)
                result = list(collection.find(document, session=session, **kwargs)) 

        except Exception as e:
            print(f"An error occurred: {e}")
            result = []

        return result

    def find_one_and_delete(self, document, collection_name, **kwargs):
        try:
            with self.client.start_session(causal_consistency=True) as session:
                collection = self.client.get_database(self.database_name).get_collection(collection_name)
                collection.find_one_and_delete(document, session=session, **kwargs)

        except Exception as e:
            print(f"An error occurred: {e}")
    
    def delete_many(self, document, collection_name, **kwargs):
        try:
            with self.client.start_session(causal_consistency=True) as session:
                collection = self.client.get_database(self.database_name).get_collection(collection_name)
                collection.delete_many(document, session=session, **kwargs)

        except Exception as e:
            print(f"An error occurred: {e}")
        
    def find_one_and_replace(self, old_document, new_document, collection_name, **kwargs):
        try:
            with self.client.start_session(causal_consistency=True) as session:
                collection = self.client.get_database(self.database_name).get_collection(collection_name)
                collection.find_one_and_replace(old_document, new_document, session=session, **kwargs)

        except Exception as e:
            print(f"An error occurred: {e}")
    
    def find_one_and_update(self, document, changes, collection_name, **kwargs):
        try:
            with self.client.start_session(causal_consistency=True) as session:
                collection = self.client.get_database(self.database_name).get_collection(collection_name)
                collection.find_one_and_update(document, changes, session=session, **kwargs)

        except Exception as e:
            print(f"An error occurred: {e}")

    def aggregate(self, pipeline, collection_name):
        try:
            with self.client.start_session(causal_consistency=True) as session:
                collection = self.client.get_database(self.database_name).get_collection(collection_name)
                result = collection.aggregate(pipeline)
                return result 
            
        except Exception as e:
            print(f"An error occurred: {e}")
            return [] 
        
    @staticmethod
    def to_object_id(value):
        return value if isinstance(value, ObjectId) else ObjectId(value)
    
    
