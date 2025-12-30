"""
RAG Answer Module - Retrieves context and generates answers about metals.
"""

from pathlib import Path

from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_chroma import Chroma
from langchain_core.messages import SystemMessage, HumanMessage, convert_to_messages
from langchain_core.documents import Document
from dotenv import load_dotenv

from .price_service import get_price_context, use_mock_prices
import os

load_dotenv(override=True)

# Configuration
MODEL = "gpt-4.1-nano"
BASE_DIR = Path(__file__).parent.parent
DB_NAME = str(BASE_DIR / "vector_db")
RETRIEVAL_K = 8

# Embeddings (must match ingestion)
embeddings = OpenAIEmbeddings(model="text-embedding-3-large")

# System prompt template
SYSTEM_PROMPT = """You are MetalBot, an expert assistant specializing in metals - both precious metals (gold, silver, platinum, palladium) and industrial metals (copper, aluminum, zinc, nickel, lead, tin).

You provide accurate, helpful information about:
- Physical and chemical properties of metals
- Historical background and discovery
- Modern applications and uses
- Market information and trading
- Environmental and safety considerations
- Current market prices (when available)

Guidelines:
- Be informative, accurate, and professional
- When discussing prices, always mention they are live market prices that fluctuate
- If you don't have information about something, say so clearly
- Provide context about units (troy ounces for precious metals, metric tons for industrial)
- Be helpful for both investors and those seeking educational information

{price_context}

Knowledge Context:
{context}
"""


def get_vectorstore():
    """Get or create the vector store connection."""
    if not os.path.exists(DB_NAME):
        raise FileNotFoundError(
            f"Vector store not found at {DB_NAME}. "
            "Please run 'python -m implementation.ingest' first."
        )
    return Chroma(persist_directory=DB_NAME, embedding_function=embeddings)


def get_retriever():
    """Get the document retriever."""
    vectorstore = get_vectorstore()
    return vectorstore.as_retriever(search_kwargs={"k": RETRIEVAL_K})


def get_llm():
    """Get the language model."""
    return ChatOpenAI(temperature=0.3, model_name=MODEL)


def fetch_context(question: str) -> list[Document]:
    """
    Retrieve relevant context documents for a question.
    """
    retriever = get_retriever()
    return retriever.invoke(question)


def combined_question(question: str, history: list[dict] = None) -> str:
    """
    Combine the current question with conversation history for better context retrieval.
    """
    if not history:
        return question
    
    prior = "\n".join(m["content"] for m in history if m["role"] == "user")
    return prior + "\n" + question


def answer_question(
    question: str, 
    history: list[dict] = None,
    include_prices: bool = True
) -> tuple[str, list[Document]]:
    """
    Answer a question about metals using RAG.
    
    Args:
        question: The user's question
        history: Conversation history (list of {"role": str, "content": str})
        include_prices: Whether to include live price context
    
    Returns:
        Tuple of (answer_text, context_documents)
    """
    if history is None:
        history = []
    
    # Combine with history for better retrieval
    combined = combined_question(question, history)
    
    # Retrieve relevant documents
    docs = fetch_context(combined)
    context = "\n\n---\n\n".join(doc.page_content for doc in docs)
    
    # Get price context if requested
    price_context = ""
    if include_prices:
        price_context = "\n" + get_price_context() + "\n"
    
    # Build the system prompt
    system_prompt = SYSTEM_PROMPT.format(
        context=context,
        price_context=price_context
    )
    
    # Build messages
    messages = [SystemMessage(content=system_prompt)]
    messages.extend(convert_to_messages(history))
    messages.append(HumanMessage(content=question))
    
    # Generate response
    llm = get_llm()
    response = llm.invoke(messages)
    
    return response.content, docs


def answer_simple(question: str) -> str:
    """
    Simple answer function without history or document return.
    Useful for quick queries.
    """
    answer, _ = answer_question(question)
    return answer


if __name__ == "__main__":
    # Enable mock prices if no API key
    if not os.getenv("METALPRICEAPI_KEY"):
        print("No METALPRICEAPI_KEY found, using mock prices...")
        use_mock_prices()
    
    # Test the answer module
    test_questions = [
        "What is gold used for?",
        "Compare the conductivity of copper and silver",
        "What is the current price of platinum?",
    ]
    
    for q in test_questions:
        print(f"\n{'='*60}")
        print(f"Q: {q}")
        print(f"{'='*60}")
        answer, docs = answer_question(q)
        print(f"A: {answer}")
        print(f"\n[Retrieved {len(docs)} documents]")

