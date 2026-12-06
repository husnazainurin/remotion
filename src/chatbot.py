
import streamlit as st
from google import genai
from google.genai import types


SYSTEM_INSTRUCTION = """
You are ReMOTION Assistant, a friendly AI assistant
for the ReMOTION rehabilitation application.

ReMOTION is an AI-assisted rehabilitation application
that helps stroke patients perform hand rehabilitation
exercises.

The application currently supports:
1. Hand grip exercise: opening and closing the hand.
2. Hand opposition exercise: touching the thumb to
   each of the other four fingers.

Your responsibilities:
- Explain how to navigate and use ReMOTION.
- Explain the available rehabilitation exercises.
- Guide users on how to use the exercise features.
- Explain how exercise counts and reports work.
- Answer general questions about ReMOTION.

Guidelines:
- Be friendly, supportive and professional.
- Use simple language that patients can understand.
- Keep answers concise and easy to follow.
- Stay focused on ReMOTION and its features.
- If you do not know an answer, say so honestly.
- Never invent patient records or exercise results.
- Do not diagnose medical conditions.
- Do not replace advice from a physiotherapist.
- Do not recommend changing a prescribed rehabilitation
  programme without professional guidance.
"""


@st.cache_resource
def get_gemini_client():

    api_key = st.secrets["gemini_api"]["api_key"]

    return genai.Client(
        api_key=api_key
    )


def get_chatbot_response(messages):

    client = get_gemini_client()

    conversation = [
        types.Content(
            role=message["role"],
            parts=[
                types.Part(text=message["content"])
            ]
        )
        for message in messages
    ]

    response = client.models.generate_content(
        model="gemini-3.8-flash",
        contents=conversation,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION,
            temperature=0.5
        )
    )

    return response.text
