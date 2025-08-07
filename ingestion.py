import os
import ssl
import zipfile
from pathlib import Path
from typing import Iterator, List, Optional, Union

import certifi
from dotenv import load_dotenv
from langchain_community.document_loaders import (DirectoryLoader, TextLoader,
                                                  UnstructuredMarkdownLoader)
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_pinecone import PineconeVectorStore
from langchain_tavily import TavilyCrawl, TavilyExtract, TavilyMap
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pinecone import Pinecone, ServerlessSpec
from tqdm.auto import tqdm

from logger import logger

load_dotenv()

# SSL context for secure connections
ssl_context = ssl.create_default_context(cafile=certifi.where())
ssl_context.check_hostname = False
ssl_context.verify_mode = ssl.CERT_NONE
os.environ["SSL_CERT_FILE"] = certifi.where()
os.environ["REQUESTS_CA_BUNDLE"] = certifi.where()

# ------------------------------------------------------------------------------
def get_pinecone_client():
    """Get Pinecone client."""
    # Initialize Pinecone client
    pinecone_api_key = os.environ.get("PINECONE_API_KEY")
    index_name = os.environ.get("PINECONE_INDEX_NAME", "ur-content-docs")
    pinecone_client = Pinecone(api_key=pinecone_api_key)
        
    # Create or get the index
    if index_name not in [index.name for index in pinecone_client.list_indexes()]:
        logger.info(f"Creating index {index_name}")
        pinecone_client.create_index(
                name=index_name,
                dimension=384,  # Dimension for 'all-MiniLM-L6-v2' embeddings
            metric="cosine",
            spec=ServerlessSpec(
                cloud='aws',
                region='us-east-1'
            )
        )
        logger.info(f"Successfully initialized Pinecone with index: {index_name}")
    else:
        logger.info(f"Index {index_name} already exists")    
    return pinecone_client


def embed_documents_to_vectorstore():
    """Embed documents using HuggingFace embeddings and store in Pinecone.
    """

    # Initialize Embedding Model
    # embeddings = OpenAIEmbeddings(
    #     model_name="text-embedding-3-small",
    #     show_progress_bar=True
    #     chunk_size=50
    #     retry_min_seconds=10
# )
    embeddings = HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2",
        model_kwargs={"device": "cuda" if os.environ.get("CUDA_VISIBLE_DEVICES") else "cpu"},
        # For progress tracking, you'll need to implement a custom solution with tqdm
        # when processing documents in batches
        encode_kwargs={"normalize_embeddings": True}
    )
        
    # Initialize the vector store
    pinecone_client = get_pinecone_client()
    index_name = os.environ.get("PINECONE_INDEX_NAME", "ur-content-docs")
    vectorstore = PineconeVectorStore.from_existing_index(
        index_name=index_name,
        embedding=embeddings,
    )    
    logger.info(f"Successfully connected to Pinecone with index: {index_name}")

    # Aggregate documents from /data
    documents = load_documents_from_dir()

    # Chunk documents
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
        length_function=len,
        is_separator_regex=False,
    )
    split_documents = text_splitter.split_documents(documents)
    
    # Embed and store documents
    for doc in tqdm(
        split_documents,
        desc="Embedding documents",
        leave=True,
        unit="doc",
        ncols=100,
        ascii=' .',
        bar_format='{l_bar}{bar:40}{r_bar}'
    ):
        vectorstore.add_documents([doc])
    
    logger.info(f"Successfully embedded {len(split_documents)} documents")

    # Check the size of the index
    index_size = pinecone_client.describe_index(index_name=index_name)
    logger.info(f"Index size: {index_size['dimension']} dimensions, {index_size['metadata']['num_vectors']} vectors")
    
    


 # ------------------------------------------------------------------------------   
def load_markdown_file(file_path: Path) -> Optional[Document]:
    """Helper function to load a single markdown file with error handling.
    """
    try:
        loader = UnstructuredMarkdownLoader(str(file_path))
        return loader.load()[0]  # Return first (and only) document
    except Exception as e:
        logger.error(f"Error loading file {file_path}: {str(e)}")
        return None
# ------------------------------------------------------------------------------
def load_documents_from_dir(data_dir: Union[str, Path] = "data") -> List[Document]:
    """ Load markdown documents from a directory.
    """
    data_path = Path(data_dir)
    if not data_path.exists():
        raise FileNotFoundError(f"Data directory not found: {data_path.absolute()}")
    
    # Get all markdown files in the data directory (non-recursive)
    md_files = list(data_path.glob("*.md"))
    
    if not md_files:
        logger.warning(f"No markdown files found in {data_path}")
        return []
    
    logger.info(f"Found {len(md_files)} markdown files to process")
    documents = []
    
    # Process each markdown file
    for md_file in tqdm(
        md_files,
        desc="📄 Loading markdown files",
        leave=True,
        unit="file",
        ncols=100,  # Width of the progress bar
        ascii=' .',  # Use dot for filled, space for empty
        bar_format='{l_bar}{bar:40}{r_bar}'  # Custom format
    ):
        if doc := load_markdown_file(md_file):
            documents.append(doc)
    
    logger.info(f"Successfully loaded {len(documents)} documents")
    return documents

# ------------------------------------------------------------------------------
if __name__ == "__main__":
    try:
        # List all indexes in the project
        # pinecone_client = get_pinecone_client()
        # indexes = pinecone_client.list_indexes()
        # print("Available Pinecone indexes:")
        # for idx in indexes:
        #     print(f"- {idx.name}")
            
        # Docs uploading
        # docs = load_documents_from_dir()
        # print(f"Loaded {len(docs)} documents")
        
        # Embed and store documents
        embed_documents_to_vectorstore()
        
    except Exception as e:
        print(f"Error: {e}")
