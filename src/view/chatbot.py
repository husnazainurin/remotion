import streamlit as st
from google import genai
from google.genai import types
from css.css_loader import load_css

from pathlib import Path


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

# Gemini API Helper
@st.cache_resource
def get_gemini_client():
    '''Initialize connection with Gemini API'''

    api_key = st.secrets["gemini_api"]["api_key"]

    return genai.Client(
        api_key=api_key
    )


def get_chatbot_response(prompts):

    '''Request response from Gemini'''

    client = get_gemini_client()

    conversation = [
        types.Content(
            role=prompt["role"],
            parts=[
                types.Part(text=prompt["content"])
            ]
        )
        for prompt in prompts
    ]

    response = client.models.generate_content(
    model="gemini-3.6-flash",
    contents=conversation,
    config=types.GenerateContentConfig(
        system_instruction=SYSTEM_INSTRUCTION,
        temperature=1.0
        )
    )

    return response.text


def render_chatbot():

    '''Handles the UI/UX of the chatbot as a floating window in homepage.'''

    
    if "remotion_chat_open" not in st.session_state:
        st.session_state.remotion_chat_open = False

    # Make the chatbot remember recent chats
    if "remotion_chat_history" not in st.session_state:
        st.session_state.remotion_chat_history = []

    # Load external css styling sheet
    ROOT_DIR = Path(__file__).resolve().parent.parent.parent
    CSS_PATH = ROOT_DIR / "css" / "chatbot.css"
    load_css(CSS_PATH)


    # Show floating launcher when chatbot is closed
    if not st.session_state.remotion_chat_open:

        with st.container(key="remotion_chatbot_launcher"):

            if st.button("💬", key="open_remotion_chatbot"):
                st.session_state.remotion_chat_open = True
                st.rerun()

    else:

        # Show chatbot window
        with st.container(key="remotion_chatbot_panel"):


            with st.container(key = 'window_bar'):
                # Window bar
                if st.button(":material/close:", key="close_remotion_chatbot"):
                    st.session_state.remotion_chat_open = False
                    st.rerun()

                with st.container(key = 'floating_island'):
                    st.write(
                        '<div style="text-align: center;">✦ AI Assistant</div>',
                        unsafe_allow_html=True,
                    )


            # Welcome message

            if not st.session_state.remotion_chat_history:

                st.session_state.remotion_chat_history.append({
                    "role": "assistant",
                    "content": "Hello! 👋 I'm your ReMOTION Assistant. How can I help you today?"
                    })


            # Chat history
            with st.container(key="chat_history"):
                for message in st.session_state.remotion_chat_history:
                    role = "assistant" if message["role"] == "assistant" else "user"

                    with st.chat_message(role):
                        st.markdown(message["content"])

            pending_area = st.container()

            
            pending_area = st.container()

            # Message input
            with st.form("remotion_chat_form", clear_on_submit=True):
                input_message, send_button = st.columns([5, 1])

                with input_message:
                    prompt = st.text_input(
                        "Message",
                        placeholder="Ask me anything...",
                        label_visibility="collapsed"
                    )
                with send_button:
                    submitted = st.form_submit_button(
                        icon=':material/arrow_forward:',
                        use_container_width=True
                    )

            if submitted and prompt.strip():

                st.session_state.remotion_chat_history.append({
                    "role": "user",
                    "content": prompt
                })

                # Render into the reserved spot, which sits above the form
                with pending_area:
                    # Show the user's message right away so it isn't hidden while waiting
                    with st.chat_message("user"):
                        st.markdown(prompt)

                    try:
                        with st.chat_message("assistant"):
                            with st.spinner("Thinking..."):
                                response = get_chatbot_response(
                                    st.session_state.remotion_chat_history
                                )

                        st.session_state.remotion_chat_history.append({
                            "role": "assistant",
                            "content": response
                        })

                    except Exception as e:
                        st.session_state.remotion_chat_history.append({
                            "role": "assistant",
                            "content": (
                                "Sorry, I'm unable to respond right now. "
                                "Please try again later."
                            )
                        })
                        print(f"Chatbot error: {e}")  # or use logging

                st.rerun()