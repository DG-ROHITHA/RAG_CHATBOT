import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
from typing import List, Dict, Any, Optional
import uuid
import numpy as np
import logging
from .config import settings

logger = logging.getLogger(__name__)

class VectorStore:
    def __init__(self):
        # Initialize embedding model
        try:
            logger.info(f"Loading embedding model: {settings.embedding_model}")
            self.embedding_model = SentenceTransformer(settings.embedding_model)
        except Exception as e:
            logger.warning(f"Failed to load configured model {settings.embedding_model}: {e}")
            logger.info("Falling back to default model: all-MiniLM-L6-v2")
            try:
                self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
            except Exception as e2:
                logger.error(f"Failed to load fallback model: {e2}")
                raise RuntimeError(f"Could not initialize any embedding model: {e2}")
        
        # Initialize Chroma client
        try:
            self.client = chromadb.PersistentClient(
                path=settings.chroma_persist_dir,
                settings=Settings(anonymized_telemetry=False)
            )
            logger.info(f"ChromaDB initialized at: {settings.chroma_persist_dir}")
        except Exception as e:
            logger.error(f"Failed to initialize ChromaDB: {e}")
            raise
        
        # Initialize collections
        self.collections = {}
        self._init_collections()
    
    def _init_collections(self):
        """Initialize or get collections"""
        collections_to_create = [
            settings.medical_knowledge_collection,
            settings.drug_database_collection,
            settings.symptoms_collection
        ]
        
        for collection_name in collections_to_create:
            try:
                self.collections[collection_name] = self.client.get_collection(collection_name)
                logger.info(f"Loaded existing collection: {collection_name}")
            except Exception as e:
                logger.info(f"Creating new collection: {collection_name}")
                self.collections[collection_name] = self.client.create_collection(collection_name)
    
    def add_documents(self, documents: List[Dict], collection_name: str) -> List[str]:
        """Add documents to a specific collection"""
        if collection_name not in self.collections:
            raise ValueError(f"Collection {collection_name} not found")
        
        if not documents:
            return []
        
        # Prepare data
        ids = [str(uuid.uuid4()) for _ in range(len(documents))]
        texts = [doc.get('content', doc.get('text', '')) for doc in documents]
        metadatas = [doc.get('metadata', {}) for doc in documents]
        
        # Generate embeddings
        embeddings = self.embedding_model.encode(texts).tolist()
        
        # Add to collection
        self.collections[collection_name].add(
            embeddings=embeddings,
            documents=texts,
            metadatas=metadatas,
            ids=ids
        )
        
        return ids
    
    def search(self, query: str, collection_name: str, k: int = 5) -> List[Dict]:
        """Search in a specific collection"""
        if collection_name not in self.collections:
            return []
        
        # Generate query embedding
        query_embedding = self.embedding_model.encode([query]).tolist()
        
        # Search
        results = self.collections[collection_name].query(
            query_embeddings=query_embedding,
            n_results=k,
            include=["documents", "metadatas", "distances"]
        )
        
        # Format results
        formatted_results = []
        if results['documents']:
            for doc, metadata, distance in zip(
                results['documents'][0],
                results['metadatas'][0],
                results['distances'][0]
            ):
                formatted_results.append({
                    'content': doc,
                    'metadata': metadata,
                    'similarity': 1 - distance,  # Convert distance to similarity
                    'distance': distance
                })
        
        return formatted_results
    
    def get_collection_stats(self, collection_name: str) -> Dict:
        """Get statistics for a collection"""
        if collection_name not in self.collections:
            return {"error": "Collection not found"}
        
        collection = self.collections[collection_name]
        return {
            'name': collection_name,
            'count': collection.count(),
            'metadata': collection.metadata or {}
        }
    
    def delete_collection(self, collection_name: str) -> bool:
        """Delete a collection"""
        try:
            self.client.delete_collection(collection_name)
            if collection_name in self.collections:
                del self.collections[collection_name]
            return True
        except:
            return False
    
    def clear_collection(self, collection_name: str) -> bool:
        """Clear all documents from a collection"""
        try:
            self.client.delete_collection(collection_name)
            self.collections[collection_name] = self.client.create_collection(collection_name)
            return True
        except:
            return False