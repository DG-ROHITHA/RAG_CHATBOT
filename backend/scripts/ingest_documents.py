"""
Document Ingestion Script for Medical RAG System
Processes PDF documents and stores embeddings in ChromaDB
"""

import sys
import os
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.vector_store import VectorStore
from app.config import settings
from pypdf import PdfReader
import logging
from typing import List, Dict
import time

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class DocumentIngester:
    def __init__(self):
        self.vector_store = VectorStore()
        logger.info("DocumentIngester initialized")
    
    def process_pdf(self, pdf_path: str, category: str) -> List[Dict]:
        """Extract text from PDF and split into chunks"""
        logger.info(f"Processing PDF: {pdf_path}")
        
        try:
            reader = PdfReader(pdf_path)
            total_pages = len(reader.pages)
            logger.info(f"Total pages: {total_pages}")
            
            documents = []
            chunk_size = 1000  # characters per chunk
            overlap = 200  # character overlap between chunks
            
            full_text = ""
            for page_num, page in enumerate(reader.pages, 1):
                try:
                    text = page.extract_text()
                    if text:
                        full_text += text + "\n"
                    
                    if page_num % 10 == 0:
                        logger.info(f"Processed {page_num}/{total_pages} pages")
                except Exception as e:
                    logger.warning(f"Error extracting page {page_num}: {e}")
                    continue
            
            # Split into chunks
            chunks = self._split_text(full_text, chunk_size, overlap)
            
            filename = Path(pdf_path).name
            for i, chunk in enumerate(chunks):
                if chunk.strip():  # Skip empty chunks
                    documents.append({
                        'content': chunk,
                        'metadata': {
                            'source': filename,
                            'category': category,
                            'chunk_id': i,
                            'total_chunks': len(chunks)
                        }
                    })
            
            logger.info(f"Created {len(documents)} chunks from {filename}")
            return documents
            
        except Exception as e:
            logger.error(f"Error processing PDF {pdf_path}: {e}", exc_info=True)
            return []
    
    def _split_text(self, text: str, chunk_size: int, overlap: int) -> List[str]:
        """Split text into overlapping chunks"""
        chunks = []
        start = 0
        text_length = len(text)
        
        while start < text_length:
            end = start + chunk_size
            chunk = text[start:end]
            
            # Try to break at sentence boundary
            if end < text_length:
                last_period = chunk.rfind('.')
                last_newline = chunk.rfind('\n')
                break_point = max(last_period, last_newline)
                
                if break_point > chunk_size * 0.5:  # At least 50% through
                    chunk = chunk[:break_point + 1]
                    end = start + break_point + 1
            
            chunks.append(chunk)
            start = end - overlap
        
        return chunks
    
    def ingest_directory(self, directory: str, category: str = None):
        """Process all PDFs in a directory"""
        directory_path = Path(directory)
        
        if not directory_path.exists():
            logger.error(f"Directory not found: {directory}")
            return
        
        pdf_files = list(directory_path.glob("*.pdf"))
        logger.info(f"Found {len(pdf_files)} PDF files in {directory}")
        
        for pdf_file in pdf_files:
            # Use filename (without extension) as category if not provided
            file_category = category or pdf_file.stem
            
            logger.info(f"\n{'='*60}")
            logger.info(f"Processing: {pdf_file.name}")
            logger.info(f"Category: {file_category}")
            logger.info(f"{'='*60}")
            
            start_time = time.time()
            
            # Extract documents from PDF
            documents = self.process_pdf(str(pdf_file), file_category)
            
            if documents:
                # Add to vector store
                try:
                    # Determine collection based on category
                    collection_name = self._get_collection_name(file_category)
                    
                    # Add documents in batches to avoid memory issues
                    batch_size = 100
                    for i in range(0, len(documents), batch_size):
                        batch = documents[i:i + batch_size]
                        ids = self.vector_store.add_documents(batch, collection_name)
                        logger.info(f"Added batch {i//batch_size + 1}: {len(ids)} chunks to {collection_name}")
                    
                    elapsed = time.time() - start_time
                    logger.info(f"✅ Successfully processed {pdf_file.name} in {elapsed:.2f}s")
                    
                except Exception as e:
                    logger.error(f"❌ Error adding documents to vector store: {e}", exc_info=True)
            else:
                logger.warning(f"⚠️ No documents extracted from {pdf_file.name}")
    
    def _get_collection_name(self, category: str) -> str:
        """Map category to collection name"""
        category_lower = category.lower()
        
        # Medical textbooks/general knowledge
        if any(keyword in category_lower for keyword in 
               ['anatomy', 'physiology', 'general', 'internal', 'medicine']):
            return settings.medical_knowledge_collection
        
        # Specific conditions/symptoms
        elif any(keyword in category_lower for keyword in 
                 ['emergency', 'cardiology', 'nephrology', 'gastrology', 'infectious']):
            return settings.symptoms_collection
        
        # Drugs and treatments
        elif any(keyword in category_lower for keyword in 
                 ['dentistry', 'pharmacy', 'drug']):
            return settings.drug_database_collection
        
        # Default to medical knowledge
        else:
            return settings.medical_knowledge_collection
    
    def get_collection_stats(self):
        """Display statistics for all collections"""
        logger.info("\n" + "="*60)
        logger.info("VECTOR STORE STATISTICS")
        logger.info("="*60)
        
        collections = [
            settings.medical_knowledge_collection,
            settings.drug_database_collection,
            settings.symptoms_collection
        ]
        
        for collection in collections:
            stats = self.vector_store.get_collection_stats(collection)
            logger.info(f"\n{collection}:")
            logger.info(f"  Documents: {stats.get('count', 0)}")


def main():
    """Main ingestion function"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Ingest medical documents into RAG system')
    parser.add_argument('--directory', type=str, required=True,
                       help='Path to directory containing PDF files')
    parser.add_argument('--category', type=str, default=None,
                       help='Category for all documents (optional)')
    parser.add_argument('--stats', action='store_true',
                       help='Show collection statistics')
    
    args = parser.parse_args()
    
    ingester = DocumentIngester()
    
    if args.stats:
        ingester.get_collection_stats()
    else:
        ingester.ingest_directory(args.directory, args.category)
        ingester.get_collection_stats()


if __name__ == "__main__":
    main()
