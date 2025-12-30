"""
Metals RAG Application - Gradio Interface
A RAG-powered assistant for metals information with live price data.
"""

import gradio as gr
from dotenv import load_dotenv
import os

from implementation.answer import answer_question
from implementation.price_service import get_prices_html, use_mock_prices

load_dotenv(override=True)

# Use mock prices if no API key configured
if not os.getenv("METALS_DEV_API_KEY"):
    print("⚠️  No METALS_DEV_API_KEY found - using demo prices")
    use_mock_prices()


def format_context(documents):
    """Format retrieved documents for display."""
    if not documents:
        return "<p style='color: #888;'>No context retrieved</p>"
    
    result = "<div style='font-family: system-ui;'>"
    result += "<h3 style='color: #ffd700; margin-bottom: 15px;'>📚 Retrieved Context</h3>"
    
    for i, doc in enumerate(documents, 1):
        metal = doc.metadata.get("metal", "Unknown")
        category = doc.metadata.get("category", "")
        source = doc.metadata.get("source", "").split("\\")[-1].split("/")[-1]
        
        result += f"""
        <div style='background: rgba(255,255,255,0.05); padding: 12px; 
                    margin: 10px 0; border-radius: 8px; border-left: 3px solid #ffd700;'>
            <div style='color: #ffd700; font-weight: bold; margin-bottom: 8px;'>
                {i}. {metal} ({category})
            </div>
            <div style='color: #ccc; font-size: 0.9em; line-height: 1.5;'>
                {doc.page_content[:400]}{'...' if len(doc.page_content) > 400 else ''}
            </div>
            <div style='color: #666; font-size: 0.8em; margin-top: 8px;'>
                Source: {source}
            </div>
        </div>
        """
    
    result += "</div>"
    return result


def chat(message, history):
    """
    Process a chat message and return the response.
    """
    if not message.strip():
        return "", history
    
    # Convert Gradio history format to our format
    chat_history = []
    if history:
        for msg in history:
            if isinstance(msg, dict):
                chat_history.append({"role": msg.get("role", "user"), "content": msg.get("content", "")})
            elif isinstance(msg, (list, tuple)) and len(msg) >= 2:
                if msg[0]:
                    chat_history.append({"role": "user", "content": msg[0]})
                if msg[1]:
                    chat_history.append({"role": "assistant", "content": msg[1]})
    
    # Get answer from RAG system
    try:
        answer, context_docs = answer_question(message, chat_history)
    except FileNotFoundError:
        answer = (
            "⚠️ The knowledge base hasn't been initialized yet. "
            "Please run the ingestion script first:\n\n"
            "```\npython -m implementation.ingest\n```"
        )
        context_docs = []
    except Exception as e:
        answer = f"❌ An error occurred: {str(e)}"
        context_docs = []
    
    # Update history using messages format
    history = history or []
    history.append({"role": "user", "content": message})
    history.append({"role": "assistant", "content": answer})
    
    return "", history, format_context(context_docs)


def refresh_prices():
    """Refresh the price display."""
    return get_prices_html()


def main():
    """Launch the Gradio application."""
    
    # Custom CSS for styling
    custom_css = """
    .gradio-container {
        font-family: 'Segoe UI', system-ui, sans-serif !important;
    }
    .price-panel {
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
        border-radius: 12px;
        padding: 20px;
    }
    .context-panel {
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
        border-radius: 12px;
    }
    """
    
    # Theme
    theme = gr.themes.Soft(
        primary_hue="amber",
        secondary_hue="slate",
        neutral_hue="slate",
        font=["Segoe UI", "system-ui", "sans-serif"]
    ).set(
        body_background_fill="*neutral_950",
        body_background_fill_dark="*neutral_950",
        block_background_fill="*neutral_900",
        block_background_fill_dark="*neutral_900",
    )
    
    # Theme and CSS in Blocks constructor (for older Gradio versions)
    with gr.Blocks(
        title="MetalBot - Metals RAG Assistant",
        theme=theme,
        css=custom_css
    ) as app:
        
        # Header
        gr.Markdown("""
        # ⚙️ MetalBot - Metals Intelligence Assistant
        
        Ask me anything about precious metals (Gold, Silver, Platinum, Palladium) 
        and industrial metals (Copper, Aluminum, Zinc, Nickel, Lead, Tin).
        I have access to detailed information and live market prices!
        """)
        
        with gr.Row():
            # Main chat column
            with gr.Column(scale=2):
                chatbot = gr.Chatbot(
                    label="💬 Chat",
                    height=500,
                    type="messages",
                )
                
                with gr.Row():
                    message = gr.Textbox(
                        label="Your Question",
                        placeholder="Ask about metals... (e.g., 'What are the uses of copper?' or 'Compare gold and platinum prices')",
                        show_label=False,
                        scale=9,
                    )
                    submit_btn = gr.Button("Send", variant="primary", scale=1)
                
                # Example questions
                gr.Examples(
                    examples=[
                        "What makes gold valuable as an investment?",
                        "Compare the electrical conductivity of copper and silver",
                        "What are the main industrial uses of aluminum?",
                        "What is the current price of platinum?",
                        "Why is nickel important for electric vehicles?",
                        "What is the environmental impact of lead mining?",
                    ],
                    inputs=message,
                    label="💡 Try these questions:",
                )
            
            # Side panel column
            with gr.Column(scale=1):
                # Price panel
                with gr.Group(elem_classes=["price-panel"]):
                    gr.Markdown("### 📊 Live Metal Prices")
                    price_display = gr.HTML(
                        value=get_prices_html(),
                        label="Prices",
                    )
                    refresh_btn = gr.Button("🔄 Refresh Prices", size="sm")
                
                # Context panel
                with gr.Group(elem_classes=["context-panel"]):
                    context_display = gr.HTML(
                        value="<p style='color: #888; padding: 20px;'>Retrieved context will appear here after you ask a question.</p>",
                        label="Retrieved Context",
                    )
        
        # Footer
        gr.Markdown("""
        ---
        <center style='color: #666;'>
        <small>
        Powered by RAG (Retrieval-Augmented Generation) | 
        Prices from MetalpriceAPI | 
        Built with LangChain & Gradio
        </small>
        </center>
        """)
        
        # Event handlers
        message.submit(
            chat,
            inputs=[message, chatbot],
            outputs=[message, chatbot, context_display]
        )
        
        submit_btn.click(
            chat,
            inputs=[message, chatbot],
            outputs=[message, chatbot, context_display]
        )
        
        refresh_btn.click(
            refresh_prices,
            outputs=[price_display]
        )
    
    # Launch the app
    app.launch(inbrowser=True, share=False)


if __name__ == "__main__":
    main()
