import os

from dotenv import load_dotenv

load_dotenv()
from typing import Any, Dict, List

from langchain import hub
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_openai import ChatOpenAI
from langchain_pinecone import PineconeVectorStore


def format_docs(docs):
    return "\n\n".join(doc.page_content for doc in docs)

def run_RAG(query: str, chat_history: List[Dict[str, Any]] = []) -> str:
    embeddings = HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2",
        model_kwargs={"device": "cuda" if os.environ.get("CUDA_VISIBLE_DEVICES") else "cpu"},
        encode_kwargs={"normalize_embeddings": True}
    )
    vectorstore = PineconeVectorStore.from_existing_index(
        index_name=os.environ.get("PINECONE_INDEX_NAME", "ur-content-docs"),
        embedding=embeddings,
    )
    chat = ChatOpenAI(
        #model_name="gpt-3.5-turbo", 
        model_name="gpt-4o-mini",
        temperature=0.7)
    retrieval_qa_chat_prompt = hub.pull("langchain-ai/retrieval-qa-chat")
    retriever = vectorstore.as_retriever()
    
    rag_chain = (
        {
            "context": (lambda x: x["input"]) | retriever | format_docs,
            "input": lambda x: x["input"],
           # "chat_history": chat_history #lambda x: format_chat_history(x["chat_history"])
        }
        | retrieval_qa_chat_prompt
        | chat
        | StrOutputParser()
    )
    
    retrieve_docs_chain = (lambda x: x["input"]) | vectorstore.as_retriever()
    chain = RunnablePassthrough() \
        .assign(context=retrieve_docs_chain) \
        .assign(answer=rag_chain)

    result = chain.invoke({"input": query, "chat_history": chat_history})

    # Better for Streamlit
    new_result = {
        "query": result["input"],
        "result": result["answer"],
        "source_docs": result["context"]
    }
    return new_result
    
if __name__ == "__main__":
    result = run_RAG("According to Seth Klarman, what is the 'margin of safety' and why is it crucial for a value investor?")
    print(result)





    