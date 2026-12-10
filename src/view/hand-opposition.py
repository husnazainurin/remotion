import streamlit as st
from pathlib import Path
import sys
import cv2
import numpy as np
import joblib

from streamlit_webrtc import webrtc_streamer, VideoProcessorBase
from assets.model.landmarker import HandLandmarkerProcessor
from assets.model.opposition_recognizer import OppositionGestureProcessor

st.set_page_config(
    page_title="Hand Opposition | ReMOTION",
    layout="wide",
)

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0,str(ROOT_DIR))

def load_css(file_name):
    css_path =ROOT_DIR / "css" /file_name 
    if css_path.exists():   
        st.html(f"<style>{css_path.read_text(encoding='utf-8')}</style>")
load_css("profile.css")
load_css("exercise.css")


st.html(
    """
    <div class="exercise-hero">
        <div class="exercise-hero-content">
            <div>
                <span class="module-pill">Full-Hand Coordination &amp; Dexterity</span>
                <h1>Hand Opposition Exercise</h1>
                <p>Touch the tip of your thumb to each fingertip in sequence—index, middle, ring, and pinky finger—continuously for 1 minute.</p>
            </div>
    </div>
    """
)

camera_col, guide_col = st.columns([7, 5], gap="large")

with camera_col:
   
    st.html(
        """
        <div class="studio-header">
            <div class="studio-title">
                <span class="live-indicator"></span>
                <span>Live Hand-Landmark Camera Feed</span>
            </div>
            <span class="studio-hint">Click <strong>START</strong> below to activate camera</span>
        </div>
        """
    )

    @st.cache_resource
    def get_processor():
        landmarker = HandLandmarkerProcessor()
        classifier = OppositionGestureProcessor(confidence_threshold=0.85)
        return landmarker, classifier
  
    class VideoProcessor(VideoProcessorBase):
        def __init__(self):
            self.landmarker, self.classifier = get_processor()

        def recv(self, frame):
            img = frame.to_ndarray(format="bgr24")
            annotated_frame, result = self.landmarker.process_frame(img)

            display_text = " "
            text_color = (0, 0, 255)  # Red for no hand detected

            if result and result.hand_landmarks:
                gesture_name, confidence = self.classifier.predict(result.hand_landmarks[0])
                if gesture_name == "Uncertain":
                    display_text = f"Uncertain ({confidence * 100:.1f}%)"
                    text_color = (0, 165, 255)
                elif gesture_name:
                    display_text = f"{gesture_name} ({confidence * 100:.1f}%)"
                    text_color = (0, 255, 0)

            if display_text:
                cv2.putText(
                    annotated_frame,
                    display_text,
                    (20, 80),  # Placed below landmarker.py's (20, 40) status text
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.9,
                    text_color,
                    2,
                    cv2.LINE_AA,
                )
            
            return frame.from_ndarray(annotated_frame, format="bgr24")

    webrtc_streamer(
        key="hand_tracking",
        video_processor_factory=VideoProcessor,
        media_stream_constraints={
            "video": True,
            "audio": False,
        },
        async_processing=True,
    )

   
    st.html(
        """
        <div class="calibration-strip">
            <div class="calib-item">📏 <strong>Distance:</strong> 40–60 cm from lens</div>
            <div class="calib-item">💡 <strong>Lighting:</strong> Bright, front-facing light</div>
            <div class="calib-item">🖐️ <strong>Position:</strong> Keep full palm inside frame</div>
        </div>
        """
    )

with guide_col:
   
    st.html(
        """
        <div class="guide-card">
            <div class="info-card-header">
                <span class="info-icon info-icon-primary">📋</span>
                <div>
                    <h4>Exercise Form Guide</h4>
                    <span class="info-subtitle">Perform slowly with controlled tension</span>
                </div>
            </div>

            <div class="step-list">
                <div class="step-item">
                    <div class="step-num">1</div>
                    <div class="step-text">
                        <strong>Thumb to Index Finger</strong>
                        <span>Start with an open palm facing the camera, then touch the tip of your thumb to the tip of your index finger.</span>
                    </div>
                </div>
                <div class="step-item">
                    <div class="step-num">2</div>
                    <div class="step-text">
                        <strong>Thumb to Middle Finger</strong>
                        <span>Release back slightly and touch the tip of your thumb to the tip of your middle finger.</span>
                    </div>
                </div>
                <div class="step-item">
                    <div class="step-num">3</div>
                    <div class="step-text">
                        <strong>Thumb to Ring Finger</strong>
                        <span>Move smoothly to touch the tip of your thumb to the tip of your ring finger.</span>
                    </div>
                </div>
                <div class="step-item">
                    <div class="step-num">4</div>
                    <div class="step-text">
                        <strong>Thumb to Pinky Finger</strong>
                        <span>Touch the tip of your thumb to the tip of your pinky finger, open your palm, and repeat the cycle for <strong>1 minute</strong>.</span>
                    </div>
                </div>
            </div>
        </div>
        """
    )

    
    st.html(
        """
        <div class="info-card" style="margin-top: 1.25rem;">
            <div class="info-card-header">
                <span class="info-icon info-icon-secondary">🔒</span>
                <div>
                    <h4>Local Webcam Privacy</h4>
                    <span class="info-subtitle">Zero Video Recording</span>
                </div>
            </div>
            <p>Your webcam feed is processed locally in real time for hand-landmark tracking and is <strong>not</strong> stored as video. Only quantitative exercise scores and repetitions are saved.</p>
        </div>
        """
    )