# MetalBot - Metals RAG Assistant

A RAG (Retrieval-Augmented Generation) application that provides information about precious and industrial metals with **live market prices**.

![Python](https://img.shields.io/badge/Python-3.9+-blue)
![Gradio](https://img.shields.io/badge/Gradio-4.0+-orange)
![LangChain](https://img.shields.io/badge/LangChain-0.2+-green)

## Features

- 🤖 **RAG-powered Q&A** - Ask questions about metals and get accurate, sourced answers
- 💰 **Live Prices** - Real-time metal prices from [Metals.dev](https://metals.dev) API
- 📚 **Comprehensive Knowledge Base** - Detailed information on 10 metals
- 🎨 **Modern UI** - Clean Gradio interface with chat and price panel

### Supported Metals

| Precious Metals | Industrial Metals |
|-----------------|-------------------|
| Gold (XAU) | Copper |
| Silver (XAG) | Aluminum |
| Platinum (XPT) | Zinc |
| Palladium (XPD) | Nickel |
| | Lead |
| | Tin |

## Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/YOUR_USERNAME/metals_rag.git
   cd metals_rag
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up environment variables**
   
   Create a `.env` file in the project root:
   ```
   OPENAI_API_KEY=your_openai_api_key
   METALS_DEV_API_KEY=your_metals_dev_api_key
   ```
   
   - Get OpenAI API key: https://platform.openai.com/api-keys
   - Get Metals.dev API key (free): https://metals.dev

4. **Ingest the knowledge base**
   ```bash
   python -m implementation.ingest
   ```

5. **Run the application**
   ```bash
   python app.py
   ```

## Project Structure

```
metals_rag/
├── app.py                    # Gradio web interface
├── requirements.txt          # Python dependencies
├── .env                      # API keys (not in repo)
├── implementation/
│   ├── answer.py             # RAG query handling
│   ├── ingest.py             # Document embedding pipeline
│   └── price_service.py      # Metals.dev API integration
├── knowledge_base/
│   ├── precious_metals/      # Gold, Silver, Platinum, Palladium
│   └── industrial_metals/    # Copper, Aluminum, Zinc, Nickel, Lead, Tin
└── vector_db/                # ChromaDB storage (generated)
```

## Usage Examples

Ask MetalBot questions like:
- "What makes gold valuable as an investment?"
- "Compare the electrical conductivity of copper and silver"
- "What is the current price of platinum?"
- "Why is nickel important for electric vehicles?"

## Tech Stack

- **LLM**: OpenAI GPT-4.1-nano
- **Embeddings**: OpenAI text-embedding-3-large
- **Vector Store**: ChromaDB
- **Framework**: LangChain
- **UI**: Gradio
- **Price API**: Metals.dev

## License

MIT License

