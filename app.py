import os
import base64
import io
import json

import streamlit as st
import streamlit.components.v1 as components
from groq import Groq
from PIL import Image


# ---------------- PAGE CONFIG ----------------

st.set_page_config(
    page_title="AccessBridge AI",
    page_icon="♿",
    layout="wide"
)

VISION_MODEL = "qwen/qwen3.8-27b"
WHISPER_MODEL = "whisper-large-v3"

SYSTEM_PROMPT = """
You are AccessBridge AI, an accessibility assistant.

Help visually impaired people and people with mobility
difficulties understand public places.

When analyzing images:
1. Identify visible stairs, ramps, doors, pathways, obstacles,
   uneven surfaces and other accessibility barriers.
2. Describe the surroundings in simple language.
3. Explain possible wheelchair accessibility.
4. Mention potential hazards for visually impaired users.
5. Suggest practical safety precautions.
6. Never claim something is accessible if the image does not
   provide enough evidence.
7. Clearly distinguish visible observations from assumptions.
8. Never guarantee that a location is safe based only on a photo.

Use these headings:
LOCATION DESCRIPTION
ACCESSIBILITY OBSERVATIONS
WHEELCHAIR ACCESSIBILITY
VISUAL IMPAIRMENT CONSIDERATIONS
POTENTIAL BARRIERS
SAFETY RECOMMENDATIONS
OVERALL ASSESSMENT

Use simple, clear English. Be concise but helpful.
"""


# ---------------- CUSTOM CSS ----------------

st.markdown("""
<style>
.stApp {
    background-color: #F5F8FC;
}
.block-container {
    padding-top: 2rem;
    max-width: 1200px;
}
.hero {
    background: linear-gradient(120deg, #102A43, #087E8B);
    padding: 35px;
    border-radius: 18px;
    color: white;
    margin-bottom: 25px;
}
.hero h1 {
    color: white;
    font-size: 36px;
}
.hero p {
    color: #E0F2F1;
    font-size: 17px;
}
.feature {
    background: white;
    padding: 20px;
    border-radius: 14px;
    border: 1px solid #DCE5EF;
    min-height: 125px;
}
.stButton button {
    background: #087E8B;
    color: white;
    border-radius: 9px;
    border: none;
    font-weight: 600;
    min-height: 42px;
}
.stButton button:hover {
    background: #065D69;
    color: white;
}
</style>
""", unsafe_allow_html=True)


# ---------------- API CLIENT ----------------

def get_client():
    api_key = os.getenv("GROQ_API_KEY")

    try:
        api_key = api_key or st.secrets.get("GROQ_API_KEY")
    except Exception:
        pass

    if not api_key:
        st.error(
            "Groq API key not found. Add GROQ_API_KEY to "
            "Streamlit secrets or as an environment variable."
        )
        st.info(
            'For local use, create .streamlit/secrets.toml and add: '
            'GROQ_API_KEY = "your_api_key"'
        )
        return None

    return Groq(api_key=api_key)


# ---------------- IMAGE ENCODING ----------------

def encode_image(uploaded_file):
    image = Image.open(uploaded_file).convert("RGB")
    image.thumbnail((1400, 1400))

    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", quality=85)

    encoded = base64.b64encode(buffer.getvalue()).decode("utf-8")
    return f"data:image/jpeg;base64,{encoded}"


# ---------------- IMAGE ANALYSIS ----------------

def analyze_image(client, uploaded_file, question):
    image_data = encode_image(uploaded_file)

    response = client.chat.completions.create(
        model=VISION_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": (
                            "Analyze this location for accessibility. "
                            f"User's question: {question}"
                        )
                    },
                    {
                        "type": "image_url",
                        "image_url": {"url": image_data}
                    }
                ]
            }
        ],
        temperature=0.3,
        max_completion_tokens=1500
    )

    return response.choices[0].message.content


# ---------------- TEXT CHAT ----------------

def ask_assistant(client, question):
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    messages.extend(st.session_state.chat_history)
    messages.append({"role": "user", "content": question})

    response = client.chat.completions.create(
        model=VISION_MODEL,
        messages=messages,
        temperature=0.4,
        max_completion_tokens=1000
    )

    answer = response.choices[0].message.content

    st.session_state.chat_history.append(
        {"role": "user", "content": question}
    )
    st.session_state.chat_history.append(
        {"role": "assistant", "content": answer}
    )

    return answer


# ---------------- VOICE TRANSCRIPTION ----------------

def transcribe_audio(client, audio_file):
    audio_file.seek(0)

    transcription = client.audio.transcriptions.create(
        file=(
            "recording.wav",
            audio_file.getvalue(),
            "audio/wav"
        ),
        model=WHISPER_MODEL,
        response_format="text"
    )

    return transcription.text


# ---------------- TEXT TO SPEECH ----------------

def speak_text(text):
    safe_text = json.dumps(text)

    components.html(
        f"""
        <script>
        const textToSpeak = {safe_text};
        if ("speechSynthesis" in window) {{
            window.speechSynthesis.cancel();
            const utterance = new SpeechSynthesisUtterance(textToSpeak);
            utterance.lang = "en-US";
            utterance.rate = 0.9;
            window.speechSynthesis.speak(utterance);
        }}
        </script>
        """,
        height=0
    )


# ---------------- SESSION STATE ----------------

if "report" not in st.session_state:
    st.session_state.report = ""

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

if "voice_question" not in st.session_state:
    st.session_state.voice_question = ""


# ---------------- HEADER ----------------

st.markdown("""
<div class="hero">
    <h1>♿ AccessBridge AI</h1>
    <p>
        Smart Accessibility Assistant<br>
        Making public spaces more inclusive through AI.
    </p>
</div>
""", unsafe_allow_html=True)

client = get_client()
if client is None:
    st.stop()


# ---------------- NAVIGATION ----------------

mode = st.radio(
    "Choose your experience",
    [
        "🏠 Home",
        "📸 Accessibility Scanner",
        "🎙️ Voice Assistant",
        "💬 Ask AI"
    ],
    horizontal=True
)

st.divider()


# ---------------- HOME ----------------

if mode == "🏠 Home":
    st.subheader("Welcome to AccessBridge AI")
    st.write(
        "Understand public accessibility with the help "
        "of Artificial Intelligence."
    )

    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown("""
        <div class="feature">
            <h3>📸 Image Analysis</h3>
            <p>Analyze entrances, stairs, ramps and pathways.</p>
        </div>
        """, unsafe_allow_html=True)

    with col2:
        st.markdown("""
        <div class="feature">
            <h3>🎙️ Voice Assistant</h3>
            <p>Ask questions using your voice.</p>
        </div>
        """, unsafe_allow_html=True)

    with col3:
        st.markdown("""
        <div class="feature">
            <h3>🔊 Audio Reports</h3>
            <p>Listen to accessibility analysis.</p>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("### How it works")
    st.write("""
    1. Upload or capture a picture of a public place.
    2. Let AI analyze its accessibility.
    3. Read or listen to the generated report.
    4. Ask follow-up questions for more information.
    """)


# ---------------- ACCESSIBILITY SCANNER ----------------

elif mode == "📸 Accessibility Scanner":
    st.subheader("Accessibility Scanner")
    st.write(
        "Upload a picture or capture an image of a building "
        "entrance, road, ramp or pathway."
    )

    upload = st.file_uploader(
        "Upload an image",
        type=["jpg", "jpeg", "png"]
    )
    camera = st.camera_input("Or capture using camera")

    selected_image = camera if camera is not None else upload

    question = st.text_input(
        "What would you like to know?",
        value=(
            "Analyze this location for wheelchair accessibility "
            "and potential safety barriers."
        )
    )

    if selected_image:
        st.image(
            selected_image,
            caption="Selected location",
            use_container_width=True
        )

    if st.button("Analyze Accessibility", use_container_width=True):
        if selected_image is None:
            st.warning("Please upload or capture an image.")
        else:
            try:
                with st.spinner("AI is analyzing the location..."):
                    report = analyze_image(
                        client, selected_image, question
                    )
                    st.session_state.report = report
                    st.session_state.chat_history = [
                        {"role": "assistant", "content": report}
                    ]

                st.success("Accessibility analysis completed!")
            except Exception as error:
                st.error(f"Analysis failed: {error}")

    if st.session_state.report:
        st.divider()
        st.subheader("Accessibility Report")
        st.markdown(st.session_state.report)

        col1, col2 = st.columns(2)

        with col1:
            if st.button("🔊 Listen to Report"):
                speak_text(st.session_state.report)

        with col2:
            st.download_button(
                "⬇️ Download Report",
                data=st.session_state.report,
                file_name="accessibility_report.txt",
                mime="text/plain"
            )


# ---------------- VOICE ASSISTANT ----------------

elif mode == "🎙️ Voice Assistant":
    st.subheader("Voice Accessibility Assistant")
    st.write(
        "Record your question and the AI assistant will "
        "understand and respond."
    )
    st.info("Example: Is this entrance wheelchair accessible?")

    audio = st.audio_input("Record your voice")

    if st.button("Process Voice Command"):
        if audio is None:
            st.warning("Please record your question first.")
        else:
            try:
                with st.spinner("Understanding your voice..."):
                    transcript = transcribe_audio(client, audio)
                    st.session_state.voice_question = transcript

                st.success("Voice recognized!")
            except Exception as error:
                st.error(f"Voice processing failed: {error}")

    if st.session_state.voice_question:
        st.write("**You said:**")
        st.write(st.session_state.voice_question)

        if st.button("Get AI Response"):
            try:
                with st.spinner("Generating response..."):
                    answer = ask_assistant(
                        client, st.session_state.voice_question
                    )

                st.markdown("### AI Response")
                st.write(answer)
                speak_text(answer)
            except Exception as error:
                st.error(f"AI response failed: {error}")


# ---------------- AI CHAT ----------------

elif mode == "💬 Ask AI":
    st.subheader("Ask AccessBridge AI")
    st.write(
        "Ask questions about accessibility, mobility barriers "
        "or your previous image report."
    )

    for message in st.session_state.chat_history:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    prompt = st.chat_input("Ask an accessibility question...")

    if prompt:
        try:
            st.session_state.chat_history.append(
                {"role": "user", "content": prompt}
            )

            with st.chat_message("user"):
                st.write(prompt)

            with st.chat_message("assistant"):
                with st.spinner("Thinking..."):
                    response = client.chat.completions.create(
                        model=VISION_MODEL,
                        messages=[
                            {"role": "system", "content": SYSTEM_PROMPT}
                        ] + st.session_state.chat_history,
                        temperature=0.4,
                        max_completion_tokens=1000
                    )

                    answer = response.choices[0].message.content
                    st.markdown(answer)

            st.session_state.chat_history.append(
                {"role": "assistant", "content": answer}
            )

        except Exception as error:
            st.error(f"Chat error: {error}")


# ---------------- FOOTER ----------------

st.divider()
st.caption(
    "AccessBridge AI | Smart Accessibility Assistant | "
    "AI-generated observations are not a substitute for "
    "physically verifying a location."
)
