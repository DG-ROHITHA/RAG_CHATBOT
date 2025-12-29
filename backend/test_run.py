# test_run.py
import sys
import os

print("=== SYSTEM CHECK ===")
print(f"Python: {sys.version}")
print(f"Working directory: {os.getcwd()}")
print(f"Python executable: {sys.executable}")

print("\n=== IMPORT CHECK ===")

# Check basic imports
try:
    from fastapi import FastAPI
    print("✅ FastAPI")
except ImportError as e:
    print(f"❌ FastAPI: {e}")

try:
    from sqlalchemy import create_engine
    print("✅ SQLAlchemy")
except ImportError as e:
    print(f"❌ SQLAlchemy: {e}")

try:
    import pydub
    print("✅ pydub")
except ImportError as e:
    print(f"❌ pydub: {e}")

try:
    import chromadb
    print("✅ chromadb")
except ImportError as e:
    print(f"❌ chromadb: {e}")

try:
    import ollama
    print("✅ ollama")
except ImportError as e:
    print(f"❌ ollama: {e}")

print("\n=== DATABASE CHECK ===")
try:
    engine = create_engine("sqlite:///./test.db", connect_args={"check_same_thread": False})
    with engine.connect():
        print("✅ Database connection successful")
except Exception as e:
    print(f"❌ Database error: {e}")

print("\n=== READY TO RUN ===")