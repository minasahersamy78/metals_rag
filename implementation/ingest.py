"""
Document Ingestion Module - Loads metal knowledge base and creates embeddings.
"""

import os
import glob
from pathlib import Path

from langchain_community.document_loaders import DirectoryLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings
from dotenv import load_dotenv

load_dotenv(override=True)

# Configuration
BASE_DIR = Path(__file__).parent.parent
DB_NAME = str(BASE_DIR / "vector_db")
KNOWLEDGE_BASE = str(BASE_DIR / "knowledge_base")

# Embeddings model
embeddings = OpenAIEmbeddings(model="text-embedding-3-large")


def fetch_documents():
    """
    Load all markdown documents from the knowledge base.
    Organizes documents by metal category (precious/industrial).
    """
    folders = glob.glob(str(Path(KNOWLEDGE_BASE) / "*"))
    documents = []
    
    for folder in folders:
        if not os.path.isdir(folder):
            continue
            
        category = os.path.basename(folder)  # e.g., "precious_metals", "industrial_metals"
        
        loader = DirectoryLoader(
            folder,
            glob="**/*.md",
            loader_cls=TextLoader,
            loader_kwargs={"encoding": "utf-8"}
        )
        
        folder_docs = loader.load()
        
        for doc in folder_docs:
            # Extract metal name from filename
            filename = os.path.basename(doc.metadata.get("source", ""))
            metal_name = filename.replace(".md", "").title()
            
            # Add metadata
            doc.metadata["category"] = category.replace("_", " ").title()
            doc.metadata["metal"] = metal_name
            doc.metadata["doc_type"] = "metal_info"
            
            documents.append(doc)
    
    return documents


def create_chunks(documents, chunk_size=500, chunk_overlap=200):
    """
    Split documents into smaller chunks for better retrieval.
    """
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n## ", "\n### ", "\n\n", "\n", " ", ""]
    )
    
    chunks = text_splitter.split_documents(documents)
    
    # Preserve metadata through chunking
    for chunk in chunks:
        # Add chunk-specific metadata if needed
        pass
    
    return chunks


def create_vectorstore(chunks):
    """
    Create ChromaDB vector store from document chunks.
    """
    # Clear existing database if it exists
    if os.path.exists(DB_NAME):
        existing_db = Chroma(persist_directory=DB_NAME, embedding_function=embeddings)
        existing_db.delete_collection()
    
    # Create new vector store
    vectorstore = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        persist_directory=DB_NAME
    )
    
    # Print stats
    collection = vectorstore._collection
    count = collection.count()
    
    sample_embedding = collection.get(limit=1, include=["embeddings"])["embeddings"][0]
    dimensions = len(sample_embedding)
    
    print(f"Created vector store with {count:,} vectors of {dimensions:,} dimensions")
    
    return vectorstore


def ingest():
    """
    Main ingestion pipeline: load documents, chunk, and embed.
    """
    print("Starting ingestion pipeline...")
    print(f"Knowledge base: {KNOWLEDGE_BASE}")
    print(f"Vector store: {DB_NAME}")
    
    # Load documents
    print("\n1. Loading documents...")
    documents = fetch_documents()
    print(f"   Loaded {len(documents)} documents")
    
    for doc in documents:
        print(f"   - {doc.metadata.get('metal', 'Unknown')}: {len(doc.page_content)} chars")
    
    # Create chunks
    print("\n2. Creating chunks...")
    chunks = create_chunks(documents)
    print(f"   Created {len(chunks)} chunks")
    
    # Create embeddings and store
    print("\n3. Creating embeddings and storing...")
    vectorstore = create_vectorstore(chunks)
    
    print("\n✅ Ingestion complete!")
    return vectorstore


if __name__ == "__main__":
    ingest()

