"""
Metals RAG Implementation Package
"""

from .price_service import (
    get_metal_price,
    get_all_prices,
    get_price_context,
    get_prices_html,
    use_mock_prices,
)
from .answer import answer_question, answer_simple
from .ingest import ingest

__all__ = [
    "get_metal_price",
    "get_all_prices", 
    "get_price_context",
    "get_prices_html",
    "use_mock_prices",
    "answer_question",
    "answer_simple",
    "ingest",
]

