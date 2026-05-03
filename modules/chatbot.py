import os
import json
from dotenv import load_dotenv
import google.generativeai as genai

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if api_key:
    genai.configure(api_key=api_key)


SYSTEM_CONTEXT = """
You are ExamBot, an AI assistant for the Exam Hall Seating Allocation System.

Your job:
- Help admins understand seating allocation
- Explain hall usage
- Explain constraints
- Answer questions about allocation stats
- Be short, clear, and professional

Rules:
- If context is given, use it
- If context is missing, still answer generally
- If API is not configured, return a helpful message
"""


class SeatingChatbot:
    def __init__(self):
        self.api_key_available = bool(api_key)
        self.model = None

        if self.api_key_available:
            try:
                self.model = genai.GenerativeModel("models/gemini-1.5-flash")
            except Exception:
                self.model = None

    def ask(self, question: str, context: dict = None) -> str:
        if not question or not question.strip():
            return "Please enter a question."

        if not self.api_key_available:
            return (
                "Gemini API key is missing. Create a .env file in your project folder "
                "and add: GEMINI_API_KEY=your_actual_api_key"
            )

        if self.model is None:
            return (
                "Gemini model could not be loaded. Check your API key, internet connection, "
                "and model name."
            )

        context_text = json.dumps(context, indent=2) if context else "No allocation context provided."

        prompt = f"""
{SYSTEM_CONTEXT}

Context:
{context_text}

User question:
{question}

Answer clearly and briefly.
"""

        try:
            response = self.model.generate_content(prompt)
            if hasattr(response, "text") and response.text:
                return response.text.strip()
            return "I could not generate a response right now."
        except Exception as e:
            return f"I encountered an issue: {str(e)}. Please try again."