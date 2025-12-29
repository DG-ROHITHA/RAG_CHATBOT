"""
Standalone Document Ingestion Script for Medical RAG System
Processes PDF documents and stores embeddings in ChromaDB
"""

import os
from pathlib import Path
from pypdf import PdfReader
import logging
from typing import List, Dict
import chromadb
from sentence_transformers import SentenceTransformer
import argparse

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class StandaloneDocumentIngester:
    def __init__(self, chroma_db_path: str = "./chroma_db"):
        logger.info("Initializing embedding model...")
        self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        
        logger.info(f"Initializing ChromaDB at {chroma_db_path}...")
        self.client = chromadb.PersistentClient(path=chroma_db_path)
        
        # Get or create collections
        self.collections = {
            'medical_knowledge': self.client.get_or_create_collection(name="medical_knowledge"),
            'drug_database': self.client.get_or_create_collection(name="drug_database"),
            'symptoms_guidelines': self.client.get_or_create_collection(name="symptoms_guidelines")
        }
        
        logger.info(f"Loaded {len(self.collections)} collections")
    
    def _split_text(self, text: str, chunk_size: int = 1000, overlap: int = 200) -> List[str]:
        """Split text into overlapping chunks"""
        chunks = []
        start = 0
        text_length = len(text)
        
        while start < text_length:
            end = start + chunk_size
            
            # Try to break at sentence boundary
            if end < text_length:
                # Look for sentence endings
                for delimiter in ['. ', '.\n', '! ', '!\n', '? ', '?\n']:
                    last_delimiter = text[start:end].rfind(delimiter)
                    if last_delimiter != -1:
                        end = start + last_delimiter + len(delimiter)
                        break
            
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            
            start = end - overlap if end < text_length else end
        
        return chunks
    
    def _get_collection_name(self, pdf_filename: str) -> str:
        """Determine which collection to use based on filename"""
        filename_lower = pdf_filename.lower()
        
        if any(keyword in filename_lower for keyword in ['drug', 'pharmacy', 'medication', 'medicine']):
            return 'drug_database'
        elif any(keyword in filename_lower for keyword in ['symptom', 'diagnosis', 'guideline', 'protocol']):
            return 'symptoms_guidelines'
        else:
            return 'medical_knowledge'
    
    def process_pdf(self, pdf_path: str) -> int:
        """Extract text from PDF and store in ChromaDB"""
        logger.info(f"Processing PDF: {pdf_path}")
        
        try:
            reader = PdfReader(pdf_path)
            total_pages = len(reader.pages)
            logger.info(f"Total pages: {total_pages}")
            
            # Determine collection
            pdf_filename = os.path.basename(pdf_path)
            collection_name = self._get_collection_name(pdf_filename)
            collection = self.collections[collection_name]
            logger.info(f"Using collection: {collection_name}")
            
            # Extract and process text
            chunk_size = 1000
            overlap = 200
            all_chunks = []
            all_metadata = []
            
            for page_num, page in enumerate(reader.pages, 1):
                try:
                    text = page.extract_text()
                    if text:
                        # Split page into chunks
                        chunks = self._split_text(text, chunk_size, overlap)
                        
                        for chunk_idx, chunk in enumerate(chunks):
                            all_chunks.append(chunk)
                            all_metadata.append({
                                "source": pdf_filename,
                                "page": page_num,
                                "chunk": chunk_idx,
                                "category": collection_name
                            })
                    
                    # Log progress every 10 pages
                    if page_num % 10 == 0:
                        logger.info(f"Processed {page_num}/{total_pages} pages, {len(all_chunks)} chunks so far")
                    
                    # Batch insert every 100 chunks to avoid memory issues
                    if len(all_chunks) >= 100:
                        self._insert_batch(collection, all_chunks, all_metadata, pdf_filename)
                        all_chunks = []
                        all_metadata = []
                
                except Exception as e:
                    logger.error(f"Error processing page {page_num}: {str(e)}")
            
            # Insert remaining chunks
            if all_chunks:
                self._insert_batch(collection, all_chunks, all_metadata, pdf_filename)
            
            logger.info(f"Successfully processed {pdf_path}")
            return total_pages
            
        except Exception as e:
            logger.error(f"Error processing PDF {pdf_path}: {str(e)}")
            raise
    
    def _insert_batch(self, collection, chunks: List[str], metadata: List[Dict], source: str):
        """Insert a batch of chunks into ChromaDB"""
        if not chunks:
            return
        
        logger.info(f"Inserting batch of {len(chunks)} chunks...")
        
        # Generate embeddings
        embeddings = self.embedding_model.encode(chunks, show_progress_bar=False).tolist()
        
        # Generate IDs
        ids = [f"{source}_chunk_{i}" for i in range(len(chunks))]
        
        # Insert into ChromaDB
        collection.add(
            embeddings=embeddings,
            documents=chunks,
            metadatas=metadata,
            ids=ids
        )
    
    def ingest_directory(self, directory: str):
        """Process all PDFs in a directory"""
        directory_path = Path(directory)
        
        if not directory_path.exists():
            logger.error(f"Directory does not exist: {directory}")
            return
        
        # Find all PDF files
        pdf_files = list(directory_path.glob("*.pdf"))
        logger.info(f"Found {len(pdf_files)} PDF files in {directory}")
        
        if not pdf_files:
            logger.warning("No PDF files found!")
            return
        
        total_pages = 0
        for pdf_file in pdf_files:
            try:
                pages = self.process_pdf(str(pdf_file))
                total_pages += pages
            except Exception as e:
                logger.error(f"Failed to process {pdf_file}: {str(e)}")
        
        logger.info(f"Ingestion complete! Processed {total_pages} total pages from {len(pdf_files)} PDFs")
        self.print_stats()
    
    def print_stats(self):
        """Print statistics about collections"""
        logger.info("\n=== Collection Statistics ===")
        for name, collection in self.collections.items():
            count = collection.count()
            logger.info(f"{name}: {count} documents")


def main():
    parser = argparse.ArgumentParser(description='Ingest PDF documents into ChromaDB')
    parser.add_argument('--directory', required=True, help='Directory containing PDF files')
    parser.add_argument('--chroma-db', default='./chroma_db', help='Path to ChromaDB storage')
    parser.add_argument('--stats', action='store_true', help='Only print statistics')
    
    args = parser.parse_args()
    
    ingester = StandaloneDocumentIngester(chroma_db_path=args.chroma_db)
    
    if args.stats:
        ingester.print_stats()
    else:
        ingester.ingest_directory(args.directory)


if __name__ == "__main__":
    main()
