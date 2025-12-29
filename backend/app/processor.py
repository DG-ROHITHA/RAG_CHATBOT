# Text splitting
from pathlib import Path
from typing import List,Dict
from unittest import TestLoader

from langchain_text_splitters import CharacterTextSplitter, RecursiveCharacterTextSplitter

# Documents
from langchain_core.documents import Document

# Embeddings
from langchain_openai import OpenAIEmbeddings
# OR for local models:
from langchain_community.embeddings import HuggingFaceEmbeddings

# Vector stores
from langchain_community.vectorstores import Chroma

# Chains and prompts
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from yaml import CLoader
#from langchain.chains import RetrievalQA

class DocumentProcessor:
    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", " ", ""]
        )
        
        # Supported file extensions and their loaders
        self.supported_extensions = {
            '.pdf': self._load_pdf,
            '.txt': self._load_text,
            '.docx': self._load_docx,
            '.doc': self._load_docx,
            '.html': self._load_html,
            '.htm': self._load_html,
            '.csv': self._load_csv,
        }
    
    def _load_pdf(self, file_path: str) -> List[Document]:
        """Load PDF documents"""
        loader = PyPDFLoader(file_path)
        return loader.load()
    
    def _load_text(self, file_path: str) -> List[Document]:
        """Load text documents"""
        loader = TestLoader(file_path, encoding='utf-8')
        return loader.load()
    
    def _load_docx(self, file_path: str) -> List[Document]:
        """Load Word documents"""
        loader = UnstructuredWordDocumentLoader(file_path)
        return loader.load()
    
    def _load_html(self, file_path: str) -> List[Document]:
        """Load HTML documents"""
        loader = BSHTMLLoader(file_path)
        return loader.load()
    
    def _load_csv(self, file_path: str) -> List[Document]:
        """Load CSV documents"""
        loader = CLoader(file_path)
        return loader.load()
    
    def process_file(self, file_path: str) -> List[Dict]:
        """Process a single file and return chunks"""
        file_path = Path(file_path)
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        extension = file_path.suffix.lower()
        if extension not in self.supported_extensions:
            raise ValueError(f"Unsupported file type: {extension}")
        
        # Load documents
        documents = self.supported_extensions[extension](str(file_path))
        
        # Add metadata
        for doc in documents:
            doc.metadata.update({
                'source': str(file_path),
                'file_type': extension[1:],
                'file_name': file_path.name,
                'file_size': file_path.stat().st_size
            })
        
        # Split into chunks
        chunks = self.text_splitter.split_documents(documents)
        
        # Convert to dict format
        result = []
        for chunk in chunks:
            result.append({
                'content': chunk.page_content,
                'metadata': chunk.metadata
            })
        
        return result
    
    def process_directory(self, directory_path: str) -> List[Dict]:
        """Process all supported files in a directory"""
        directory = Path(directory_path)
        if not directory.exists():
            raise FileNotFoundError(f"Directory not found: {directory}")
        
        all_chunks = []
        for file_path in directory.rglob('*'):
            if file_path.is_file() and file_path.suffix.lower() in self.supported_extensions:
                try:
                    chunks = self.process_file(str(file_path))
                    all_chunks.extend(chunks)
                    print(f"✓ Processed: {file_path.name} -> {len(chunks)} chunks")
                except Exception as e:
                    print(f"✗ Failed to process {file_path.name}: {e}")
        
        return all_chunks