import streamlit as st
import requests
import time
import base64
from gtts import gTTS
import speech_recognition as sr
import tempfile
import os
import pygame  # YEH ADD KIYA - file lock fix ke liye

API_URL = "http://127.0.0.1:5051"

st.set_page_config(page_title="🤖 RAG Company Assistant", layout="wide")

# ========== COLORFUL DARK THEME ==========
st.markdown("""
<style>
    /* Main Background */
    .main { 
        background: linear-gradient(135deg, #0a0a0a 0%, #1a1a2e 50%, #0a0a0a 100%);
    }
    .stApp { 
        background: linear-gradient(135deg, #0a0a0a 0%, #1a1a2e 50%, #0a0a0a 100%);
    }
    
    /* Header Gradient */
    .header-gradient {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 50%, #f093fb 100%);
        padding: 30px;
        border-radius: 20px;
        text-align: center;
        margin-bottom: 30px;
        box-shadow: 0 10px 40px rgba(102, 126, 234, 0.5);
    }
    
    /* Company Cards */
    .company-card {
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
        border: 2px solid;
        border-image: linear-gradient(135deg, #667eea, #764ba2, #f093fb) 1;
        padding: 25px;
        border-radius: 20px;
        margin: 15px 0;
        box-shadow: 0 8px 32px rgba(102, 126, 234, 0.3);
        transition: all 0.3s ease;
    }
    
    .company-card:hover {
        transform: translateY(-5px);
        box-shadow: 0 12px 48px rgba(102, 126, 234, 0.5);
    }
    
    /* Chat Messages */
    .user-msg {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 15px 20px;
        border-radius: 20px 20px 5px 20px;
        margin: 10px 0;
        margin-left: 15%;
        box-shadow: 0 4px 15px rgba(102, 126, 234, 0.4);
        animation: slideInRight 0.3s ease;
    }
    
    .bot-msg {
        background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
        color: white;
        padding: 15px 20px;
        border-radius: 20px 20px 20px 5px;
        margin: 10px 0;
        margin-right: 15%;
        box-shadow: 0 4px 15px rgba(245, 87, 108, 0.4);
        animation: slideInLeft 0.3s ease;
    }
    
    /* Form Container */
    .form-container {
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
        padding: 30px;
        border-radius: 20px;
        border: 2px solid;
        border-image: linear-gradient(135deg, #4facfe, #00f2fe) 1;
        box-shadow: 0 8px 32px rgba(79, 172, 254, 0.3);
        margin: 20px 0;
    }
    
    /* Buttons */
    .stButton>button {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        border: none;
        border-radius: 25px;
        padding: 12px 30px;
        font-weight: 600;
        font-size: 16px;
        box-shadow: 0 4px 15px rgba(102, 126, 234, 0.4);
        transition: all 0.3s ease;
    }
    
    .stButton>button:hover {
        transform: translateY(-3px);
        box-shadow: 0 8px 25px rgba(102, 126, 234, 0.6);
    }
    
    /* Input Fields */
    .stTextInput>div>div>input {
        background: #0f0f23;
        color: white;
        border-radius: 15px;
        border: 2px solid #667eea;
        padding: 12px 20px;
        font-size: 16px;
    }
    
    .stTextArea>div>div>textarea {
        background: #0f0f23;
        color: white;
        border-radius: 15px;
        border: 2px solid #667eea;
        padding: 12px 20px;
    }
    
    /* Success/Error Messages */
    .success-box {
        background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);
        color: white;
        padding: 20px;
        border-radius: 15px;
        text-align: center;
        font-weight: 600;
        box-shadow: 0 4px 15px rgba(17, 153, 142, 0.4);
        animation: pulse 0.5s ease;
    }
    
    .error-box {
        background: linear-gradient(135deg, #ee0979 0%, #ff6a00 100%);
        color: white;
        padding: 20px;
        border-radius: 15px;
        text-align: center;
        font-weight: 600;
        box-shadow: 0 4px 15px rgba(238, 9, 121, 0.4);
    }
    
    /* Sidebar */
    div[data-testid="stSidebar"] { 
        background: linear-gradient(180deg, #0f0f23 0%, #1a1a2e 100%);
        border-right: 2px solid #667eea;
    }
    
    /* Text Colors */
    h1, h2, h3, h4, h5, h6 { color: white !important; }
    label { color: #ccccff !important; font-weight: 500 !important; }
    p { color: #e0e0e0; }
    
    /* Recording Indicator */
    .recording {
        animation: pulse 1s infinite;
        color: #ff6a00;
        font-weight: bold;
    }
    
    /* Animations */
    @keyframes slideInRight {
        from { opacity: 0; transform: translateX(50px); }
        to { opacity: 1; transform: translateX(0); }
    }
    
    @keyframes slideInLeft {
        from { opacity: 0; transform: translateX(-50px); }
        to { opacity: 1; transform: translateX(0); }
    }
    
    @keyframes pulse {
        0%, 100% { transform: scale(1); }
        50% { transform: scale(1.05); }
    }
    
    /* Loading Spinner */
    .stSpinner > div {
        border-color: #667eea !important;
    }
</style>
""", unsafe_allow_html=True)

# ========== IMPROVED SPEECH FUNCTIONS ==========

# Initialize pygame mixer for better audio handling
try:
    pygame.mixer.init()
except:
    pass

def speech_to_text():
    """
    Microphone se speech capture karke text return karta hai
    """
    recognizer = sr.Recognizer()
    
    try:
        with sr.Microphone() as source:
            st.info("🎤 Bol raha hoon... Mic se baat karein!")
            recognizer.adjust_for_ambient_noise(source, duration=0.5)
            audio = recognizer.listen(source, timeout=10, phrase_time_limit=15)
            
            st.info("🔄 Samajh raha hoon...")
            text = recognizer.recognize_google(audio, language='en-US')
            
            return text
            
    except sr.WaitTimeoutError:
        return "⏱ Timeout! Kuch nahi suna."
    except sr.UnknownValueError:
        return "❌ Samajh nahi aaya. Dubara bolo."
    except sr.RequestError as e:
        return f"❌ Speech Recognition Error: {e}"
    except Exception as e:
        return f"❌ Error: {str(e)}"

def text_to_speech_improved(text: str, autoplay: bool = True):
    """
    IMPROVED VERSION - File lock issue fix ke saath
    Text ko speech mein convert karke play karta hai
    """
    temp_file = None
    try:
        # Temporary file with unique name
        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.mp3')
        temp_filename = temp_file.name
        temp_file.close()
        
        # Generate speech
        tts = gTTS(text=text, lang='en', slow=False)
        tts.save(temp_filename)
        
        # Wait a bit for file to be fully written
        time.sleep(0.2)
        
        # Read and play using pygame (better file handling)
        try:
            pygame.mixer.music.load(temp_filename)
            pygame.mixer.music.play()
            
            # Wait for playback to finish
            while pygame.mixer.music.get_busy():
                pygame.time.Clock().tick(10)
                time.sleep(0.1)
            
            # Small delay before cleanup
            time.sleep(0.3)
            
        except:
            # Fallback to streamlit audio if pygame fails
            with open(temp_filename, 'rb') as audio_file:
                audio_bytes = audio_file.read()
            st.audio(audio_bytes, format='audio/mp3', autoplay=autoplay)
            time.sleep(1)
        
        # Cleanup - try multiple times if needed
        for attempt in range(3):
            try:
                if os.path.exists(temp_filename):
                    os.unlink(temp_filename)
                break
            except:
                time.sleep(0.5)
                
    except Exception as e:
        st.error(f"❌ TTS Error: {str(e)}")
        # Cleanup on error
        if temp_file and os.path.exists(temp_file.name):
            try:
                os.unlink(temp_file.name)
            except:
                pass

# ========== SESSION STATE ==========
if "messages" not in st.session_state:
    st.session_state.messages = []
if "current_page" not in st.session_state:
    st.session_state.current_page = "add_company"
if "selected_company" not in st.session_state:
    st.session_state.selected_company = None
if "listening" not in st.session_state:
    st.session_state.listening = False

# ========== SIDEBAR ==========
with st.sidebar:
    st.markdown('<div class="header-gradient"><h1>🎯 Navigation</h1></div>', unsafe_allow_html=True)
    
    if st.button("➕ Add Company", use_container_width=True):
        st.session_state.current_page = "add_company"
        st.rerun()
    
    if st.button("💬 Chat", use_container_width=True):
        st.session_state.current_page = "chat"
        st.rerun()
    
    if st.button("📂 View Companies", use_container_width=True):
        st.session_state.current_page = "companies"
        st.rerun()
    
    st.markdown("---")
    
    if st.session_state.selected_company:
        st.markdown(f"""
        <div class="company-card">
            <h4>🎯 Active Company:</h4>
            <h3 style="color: #667eea;">{st.session_state.selected_company}</h3>
        </div>
        """, unsafe_allow_html=True)

# ========== ADD COMPANY PAGE ==========
if st.session_state.current_page == "add_company":
    st.markdown('<div class="header-gradient"><h1>➕ Add New Company</h1><p>Company ka naam aur website URL daalein</p></div>', unsafe_allow_html=True)
    
    st.markdown('<div class="form-container">', unsafe_allow_html=True)
    
    with st.form("add_company_form"):
        st.markdown("### 📝 Company Details")
        
        company_name = st.text_input(
            "🏢 Company Name *",
            placeholder="Example: TechCorp, ABC University, XYZ Hospital"
        )
        
        website_url = st.text_input(
            "🔗 Website URL *",
            placeholder="https://example.com"
        )
        
        st.markdown("---")
        
        submit = st.form_submit_button("🚀 Scrape & Add", use_container_width=True)
        
        if submit:
            if not company_name or not website_url:
                st.markdown('<div class="error-box">⚠ Company name aur URL dono required hain!</div>', unsafe_allow_html=True)
            elif not website_url.startswith(('http://', 'https://')):
                st.markdown('<div class="error-box">⚠ URL http:// ya https:// se start hona chahiye!</div>', unsafe_allow_html=True)
            else:
                with st.spinner(f"🔍 Scraping {company_name}... Wait karein..."):
                    try:
                        response = requests.post(
                            f"{API_URL}/api/add_company",
                            json={"name": company_name, "url": website_url},
                            timeout=60
                        )
                        
                        if response.status_code == 200:
                            data = response.json()
                            st.markdown(f'<div class="success-box">{data["message"]}<br>📊 Content: {data["content_length"]} characters</div>', unsafe_allow_html=True)
                            st.balloons()
                            time.sleep(2)
                            st.rerun()
                        else:
                            st.markdown('<div class="error-box">❌ Error adding company!</div>', unsafe_allow_html=True)
                            
                    except Exception as e:
                        st.markdown(f'<div class="error-box">❌ Error: {str(e)}</div>', unsafe_allow_html=True)
    
    st.markdown('</div>', unsafe_allow_html=True)

# ========== VIEW COMPANIES PAGE ==========
elif st.session_state.current_page == "companies":
    st.markdown('<div class="header-gradient"><h1>📂 Saved Companies</h1><p>Apni saved companies dekhen aur select karen</p></div>', unsafe_allow_html=True)
    
    try:
        response = requests.get(f"{API_URL}/api/companies", timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            companies = data.get("companies", [])
            
            if len(companies) == 0:
                st.info("📭 Koi company saved nahi hai. Pehle company add karein!")
            else:
                st.success(f"✅ Total Companies: {len(companies)}")
                
                for company in companies:
                    st.markdown(f"""
                    <div class="company-card">
                        <h3>🏢 {company['name']}</h3>
                        <p>🔗 <b>URL:</b> {company['url']}</p>
                        <p>📅 <b>Added:</b> {company['created_at']}</p>
                    </div>
                    """, unsafe_allow_html=True)
                    
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        if st.button(f"✅ Select & Chat", key=f"select_{company['name']}"):
                            st.session_state.selected_company = company['name']
                            st.session_state.current_page = "chat"
                            st.session_state.messages = []
                            st.success(f"🎯 {company['name']} selected!")
                            time.sleep(1)
                            st.rerun()
                    
                    with col2:
                        if st.button(f"🗑 Delete", key=f"delete_{company['name']}"):
                            try:
                                del_response = requests.delete(f"{API_URL}/api/delete_company/{company['name']}")
                                if del_response.status_code == 200:
                                    st.success("✅ Deleted!")
                                    time.sleep(1)
                                    st.rerun()
                            except:
                                st.error("❌ Delete failed!")
                    
                    st.markdown("---")
                    
    except Exception as e:
        st.error(f"❌ Error loading companies: {str(e)}")

# ========== IMPROVED CHAT PAGE WITH BETTER SPEECH ==========
elif st.session_state.current_page == "chat":
    
    if not st.session_state.selected_company:
        st.markdown('<div class="header-gradient"><h1>⚠ No Company Selected</h1><p>Pehle company select karein!</p></div>', unsafe_allow_html=True)
        
        if st.button("📂 Go to Companies", use_container_width=True):
            st.session_state.current_page = "companies"
            st.rerun()
    
    else:
        st.markdown(f'<div class="header-gradient"><h1>💬 Chat with {st.session_state.selected_company}</h1><p>🎤 Voice ya Text dono se pooch sakte hain!</p></div>', unsafe_allow_html=True)
        
        # Chat History
        for msg in st.session_state.messages:
            if msg["role"] == "user":
                st.markdown(f'<div class="user-msg">👤 {msg["text"]}</div>', unsafe_allow_html=True)
            else:
                st.markdown(f'<div class="bot-msg">🤖 {msg["text"]}</div>', unsafe_allow_html=True)
        
        st.markdown("---")
        
        # Speech Input Button
        col1, col2 = st.columns([1, 4])
        
        with col1:
            if st.button("🎤 Mic", use_container_width=True):
                
                # STEP 1: Capture speech
                speech_text = speech_to_text()
                
                if speech_text and not speech_text.startswith("❌") and not speech_text.startswith("⏱"):
                    
                    # STEP 2: Show user input in text
                    st.markdown(f'<div class="user-msg">👤 {speech_text}</div>', unsafe_allow_html=True)
                    
                    # STEP 3: Repeat user input in voice (yeh aapne manga tha)
                    st.info(f"🎤 Aapne kaha: {speech_text}")
                    text_to_speech_improved(f"You said: {speech_text}")
                    
                    # Add to chat history
                    st.session_state.messages.append({"role": "user", "text": speech_text})
                    
                    # STEP 4: Get AI answer
                    with st.spinner("🤔 Soch raha hoon..."):
                        try:
                            response = requests.post(
                                f"{API_URL}/api/chat",
                                json={
                                    "company_name": st.session_state.selected_company,
                                    "question": speech_text
                                },
                                timeout=30
                            )
                            
                            if response.status_code == 200:
                                answer = response.json().get("answer", "Sorry, no answer!")
                            else:
                                answer = "❌ Error getting answer!"
                                
                        except Exception as e:
                            answer = f"❌ Error: {str(e)}"
                    
                    # STEP 5: Show answer in TEXT
                    st.markdown(f'<div class="bot-msg">🤖 {answer}</div>', unsafe_allow_html=True)
                    st.success(f"✅ Answer: {answer}")
                    
                    # Add to chat history
                    st.session_state.messages.append({"role": "bot", "text": answer})
                    
                    # STEP 6: Play FULL answer in VOICE
                    st.info("🔊 Answer bol raha hoon...")
                    text_to_speech_improved(answer)
                    
                    # Refresh to show in chat history
                    time.sleep(1)
                    st.rerun()
                else:
                    st.error(speech_text)
        
        # Text Input (same as before)
        with st.form("chat_form", clear_on_submit=True):
            user_input = st.text_input("💬 Your Question:", placeholder="Type karein ya Mic button dabayein...")
            send = st.form_submit_button("Send 📤", use_container_width=True)
            
            if send and user_input.strip():
                
                # Add user message
                st.session_state.messages.append({"role": "user", "text": user_input})
                
                # Get answer from API
                with st.spinner("🤔 Thinking..."):
                    try:
                        response = requests.post(
                            f"{API_URL}/api/chat",
                            json={
                                "company_name": st.session_state.selected_company,
                                "question": user_input
                            },
                            timeout=30
                        )
                        
                        if response.status_code == 200:
                            answer = response.json().get("answer", "Sorry, no answer!")
                        else:
                            answer = "❌ Error getting answer!"
                            
                    except Exception as e:
                        answer = f"❌ Error: {str(e)}"
                
                # Add bot answer
                st.session_state.messages.append({"role": "bot", "text": answer})
                
                # Show answer in chat
                st.markdown(f'<div class="bot-msg">🤖 {answer}</div>', unsafe_allow_html=True)
                
                # Play answer voice
                text_to_speech_improved(answer)
                
                time.sleep(1)
                st.rerun()
        
        # Clear Chat
        if st.button("🗑 Clear Chat", use_container_width=True):
            st.session_state.messages = []
            st.rerun()