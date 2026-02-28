import streamlit as st
import os
import json
import uuid
import asyncio
from datetime import datetime
import google.generativeai as genai
import edge_tts

st.set_page_config(
    page_title="U.By narrative studio",
    page_icon="🎬",
    layout="wide"
)

if 'current_page' not in st.session_state:
    st.session_state.current_page = "Home"

# Minimal Custom CSS for Submit Button ONLY
st.markdown("""
<style>
/* Target ONLY the main form submit button with advanced gradient */
div[data-testid="stFormSubmitButton"] > button {
    background: linear-gradient(to right, #c026d3, #db2777) !important;
    color: white !important;
    border: none !important;
    width: 100% !important;
    border-radius: 8px !important;
    font-weight: bold !important;
    padding: 0.6rem 1rem !important;
    transition: transform 0.2s, box-shadow 0.2s !important;
}

div[data-testid="stFormSubmitButton"] > button:hover {
    transform: translateY(-2px) !important;
    box-shadow: 0 4px 12px rgba(219, 39, 119, 0.4) !important;
}

/* Sembunyikan tombol "Deploy" bawaan alat Streamlit di kanan atas */
[data-testid="stAppDeployButton"] {
    display: none !important;
}

/* Perkecil lebar sidebar */
[data-testid="stSidebar"] {
    min-width: 250px !important;
    max-width: 250px !important;
}

/* Perkecil ukuran font sidebar */
[data-testid="stSidebar"] button { font-size: 14px !important; }
[data-testid="stSidebar"] p { font-size: 14px !important; }
</style>
""", unsafe_allow_html=True)

# Application Header - Moved to sidebar for a cleaner main layout

# System-wide Facial Consistency Lock
LOCK_TEXT = "Enable stric facial consistency mode, prioritize the facial features from the provided reference image for all subsequent generations, maintain the subject's identity accurately while only adapting the pose, lighting and background, Do not alter the core facial structure."

def sanitize_folder_name(name):
    keepcharacters = (' ', '.', '_', '-')
    return "".join(c for c in name if c.isalnum() or c in keepcharacters).rstrip().replace(' ', '_')

async def generate_voiceover(text, voice, output_path):
    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(output_path)

# Ensure outputs directory exists
os.makedirs("outputs", exist_ok=True)

# --- History System ---
HISTORY_FILE = "history.json"

def load_history():
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []

def save_history(entry):
    history = load_history()
    history.insert(0, entry) # Insert at front for newest-first order
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=4)

# --- Character System ---
CHARACTERS_FILE = "characters.json"

def load_characters():
    if os.path.exists(CHARACTERS_FILE):
        try:
            with open(CHARACTERS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def save_character(name, blueprint):
    chars = load_characters()
    chars[name] = blueprint
    with open(CHARACTERS_FILE, "w", encoding="utf-8") as f:
        json.dump(chars, f, indent=4)

# --- API Keys System ---
API_KEY_FILE = "saved_api_keys.json"

def load_api_keys():
    if os.path.exists(API_KEY_FILE):
        try:
            with open(API_KEY_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def save_api_keys(keys_dict):
    with open(API_KEY_FILE, "w", encoding="utf-8") as f:
        json.dump(keys_dict, f, indent=4)

# --- Sidebar ---
st.sidebar.markdown("""
    <style>
    /* Mengubah tombol primary menjadi Glass Block untuk Active State */
    [data-testid="stSidebar"] button[kind="primary"] {
        background: rgba(255, 255, 255, 0.15) !important;
        backdrop-filter: blur(10px) !important;
        -webkit-backdrop-filter: blur(10px) !important;
        border: 1px solid rgba(255, 255, 255, 0.2) !important;
        color: white !important;
        font-weight: bold !important;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1) !important;
    }
    /* Memastikan tombol biasa (inactive) tetap menyatu dengan background */
    [data-testid="stSidebar"] button[kind="secondary"] {
        background: transparent !important;
        border: none !important;
        color: #a0a0a0 !important;
    }
    [data-testid="stSidebar"] button[kind="secondary"]:hover {
        color: white !important;
        background: rgba(255, 255, 255, 0.05) !important;
    }
    
    /* 1. Buka segel kotak kode agar elemen di dalamnya bisa keluar batas */
    [data-testid="stCodeBlock"] {
        overflow: visible !important;
        position: relative !important;
    }
    [data-testid="stCodeBlock"] > div {
        overflow: visible !important;
    }
    /* 2. Tarik paksa tombol copy ke atas kanan luar kotak */
    [data-testid="stCodeBlock"] button {
        position: absolute !important;
        top: -45px !important; /* Angka ini menariknya ke atas sejajar teks Scene */
        right: 5px !important; /* Menggeser mentok ke kanan */
        z-index: 9999 !important;
        background: transparent !important;
    }
    /* 3. Rapatkan jarak agar posisinya pas */
    .element-container:has([data-testid="stCodeBlock"]) {
        margin-top: -10px !important;
    }
    </style>
    <div style='text-align: center; margin-top: -60px; margin-bottom: -10px;'>
        <div style='display: flex; align-items: center; justify-content: center; gap: 8px;'>
            <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="url(#logo-grad)" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
                <defs>
                    <linearGradient id="logo-grad" x1="0%" y1="0%" x2="100%" y2="100%">
                        <stop offset="0%" style="stop-color:#c026d3;stop-opacity:1" />
                        <stop offset="100%" style="stop-color:#f43f5e;stop-opacity:1" />
                    </linearGradient>
                </defs>
                <path d="M23 7l-7 5 7 5V7z"></path>
                <rect x="1" y="5" width="15" height="14" rx="2" ry="2"></rect>
            </svg>
            <h2 style='margin: 0; font-size: 28px; font-weight: 800;'>U.By</h2>
        </div>
        <p style='font-size: 11px; letter-spacing: 1.5px; color: #a0a0a0; margin-top: 2px; font-weight: 600;'>SHORT STUDIO MASTER</p>
    </div>
""", unsafe_allow_html=True)

if st.sidebar.button("🏠 Home", type="primary" if st.session_state.current_page == "Home" else "secondary", use_container_width=True):
    st.session_state.current_page = "Home"
if st.sidebar.button("✨ Imagine", type="primary" if st.session_state.current_page == "Imagine" else "secondary", use_container_width=True):
    st.session_state.current_page = "Imagine"
if st.sidebar.button("⚙️ API Input", type="primary" if st.session_state.current_page == "API Input" else "secondary", use_container_width=True):
    st.session_state.current_page = "API Input"
if st.sidebar.button("📁 Saved Generations", type="primary" if st.session_state.current_page == "History" else "secondary", use_container_width=True):
    st.session_state.current_page = "History"
if st.sidebar.button("🎭 Character Vault", type="primary" if st.session_state.current_page == "Character Vault" else "secondary", use_container_width=True):
    st.session_state.current_page = "Character Vault"
st.sidebar.divider()
if st.sidebar.button("ℹ️ About U.By Studio", type="primary" if st.session_state.current_page == "About" else "secondary", use_container_width=True):
    st.session_state.current_page = "About"

# --- PAGE ROUTING LOGIC --- #
if st.session_state.current_page == "About":
    st.title("ℹ️ About U.By Short Studio Master")
    st.markdown("""
    **U.By is the Ultimate AI-Powered Narrative & Storyboard Studio**, dirancang khusus untuk pembuat konten video pendek (Shorts/Reels) kelas profesional.

    ### Key Features:
    - **Advanced Sequential Directing**: Otomatis memecah narasi menjadi 10 scene padat dengan instruksi kamera profesional (Fast cut, Flash cut, Multi-angle) untuk retensi maksimal.
    - **Strict Facial Consistency**: Menjamin identitas karakter tidak berubah di setiap frame dengan injeksi prompt pengunci (locking prompt).
    - **AI Auto-Blueprint Character Vault**: Sistem penyimpanan karakter pintar yang otomatis menerjemahkan ide kasar menjadi deskripsi anatomi/fisik hyper-detail menggunakan Vision AI.
    - **Dynamic B-Roll & Micro-Expressions**: Logika penyutradaraan yang mengatur rasio kemunculan aktor utama dan B-Roll (60/40), dilengkapi dengan instruksi ekspresi wajah spesifik per adegan.
    - **Seamless History Management**: Sistem penyimpanan lokal otomatis untuk memuat ulang, memodifikasi, atau membuat sekuel dari project sebelumnya tanpa membuang kuota API.
    """)

elif st.session_state.current_page == "API Input":
    spacer_left, main_content, spacer_right = st.columns([1, 2.5, 1])
    with main_content:
        st.subheader("⚙️ API Input")
        with st.container(border=True):
            st.markdown("Kelola kunci API Gemini Anda. Data disimpan aman secara lokal.")
        
            saved_keys = load_api_keys()
        
            # Pilihan Key Tersimpan
            key_options = ["-- Tambah Key Baru --"] + list(saved_keys.keys())
        
            # Default pilihan pada dropdown jika global api key sudah di set dari sesi sebelumnya
            default_index = 0
            current_active = st.session_state.get("global_api_key", "")
            for i, (k_name, k_val) in enumerate(saved_keys.items()):
                if k_val == current_active:
                    default_index = i + 1
                    break

            col_sel, col_del = st.columns([4, 1], vertical_alignment="bottom")
            selected_key_name = col_sel.selectbox("🔑 Pilih API Key Tersimpan", options=key_options, index=default_index)

            if selected_key_name != "-- Tambah Key Baru --":
                st.session_state["global_api_key"] = saved_keys[selected_key_name]
                st.success(f"✅ **{selected_key_name}** aktif dan siap digunakan!")
            
                if col_del.button("🗑️ Hapus Key", key=f"del_key_{selected_key_name}", use_container_width=True):
                    del saved_keys[selected_key_name]
                    save_api_keys(saved_keys)
                    st.session_state["global_api_key"] = ""
                    st.rerun()
            else:
                st.info("Anda belum memilih API Key aktif. Masukkan key baru di bawah ini:")
                st.markdown("#### Tambah API Key Baru")
                new_key_title = st.text_input("Alias / Nama Key", placeholder="Contoh: Akun Gemini Utama")
                new_key_value = st.text_input("Masukkan API Key Baru", type="password")
            
                if st.button("💾 Simpan & Gunakan Key", use_container_width=True, type="primary"):
                    if new_key_title and new_key_value:
                        if new_key_title in saved_keys:
                            st.error("Nama Key sudah ada. Gunakan nama lain.")
                        else:
                            saved_keys[new_key_title] = new_key_value
                            save_api_keys(saved_keys)
                            st.session_state["global_api_key"] = new_key_value
                            st.success("API Key berhasil disimpan!")
                            st.rerun()
                    else:
                        st.error("Nama dan Value API Key tidak boleh kosong.")

elif st.session_state.current_page == "History":
    st.subheader("📁 Saved Generations")
    history_data = load_history()
    
    if history_data:
        # State to track which history item is currently selected for viewing
        if 'selected_history_idx' not in st.session_state:
            st.session_state.selected_history_idx = None

        # --- GRID VIEW (3 Columns) ---
        cols = st.columns(3)
        for i, item in enumerate(history_data):
            # Tentukan kolom mana (0, 1, atau 2)
            col = cols[i % 3]
            with col:
                with st.container(border=True):
                    # Tampilan Kartu
                    st.markdown(f"#### {item['topic'][:25]}")
                    st.caption(f"🗓️ {item['timestamp']}")
                    st.caption(f"🎨 Style: {item['style']}")
                    
                    # Tombol Load & Delete
                    btn_col1, btn_col2 = st.columns(2)
                    
                    if btn_col1.button("📂 Load", key=f"load_{i}", use_container_width=True):
                        st.session_state.selected_history_idx = i
                        
                    if btn_col2.button("🗑️ Delete", key=f"del_{i}", type="primary", use_container_width=True):
                        # Logika Penghapusan
                        del history_data[i]
                        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
                            json.dump(history_data, f, indent=4)
                        
                        # Reset view jika yang dihapus sedang dibuka
                        if st.session_state.selected_history_idx == i:
                            st.session_state.selected_history_idx = None
                        elif st.session_state.selected_history_idx is not None and st.session_state.selected_history_idx > i:
                            st.session_state.selected_history_idx -= 1
                            
                        st.rerun()

        st.markdown("---")
        
        # --- DETAIL VIEW ---
        if st.session_state.selected_history_idx is not None:
            idx = st.session_state.selected_history_idx
            # Proteksi index jika history berubah
            if idx < len(history_data):
                selected_history = history_data[idx]
                
                with st.container(border=True):
                    st.success(f"📂 Viewing Memos: **{selected_history['topic']}**")
                    
                    st.markdown("### 📋 Narrative Script")
                    st.info(selected_history['narration'])
                    
                    st.markdown("### 🎬 Storyboard Sequences")
                    export_text = f"TITLE: {selected_history['topic']}\nSTYLE: {selected_history['style']}\n\n=== NARRATION ===\n{selected_history['narration']}\n\n=== VIDEO PROMPTS ===\n"
                    
                    for j, p in enumerate(selected_history['prompts'], start=1):
                        export_text += f"\n[SCENE {j}]\n{p}\n"
                        with st.container(border=True):
                            st.markdown(f"**Scene {j}**")
                            st.code(p, language="markdown")
                            
                    st.markdown("---")
                    with st.expander("🚀 YouTube SEO & Metadata (Ready to Upload)", expanded=True):
                        metadata_seo = selected_history.get("metadata", {})
                        if metadata_seo:
                            st.info("Gunakan metadata di bawah ini untuk memaksimalkan jangkauan algoritma YouTube Shorts Anda.")
                            st.markdown("**📌 Clickbait Titles:**")
                            for t in metadata_seo.get("titles", []):
                                st.markdown(f"- {t}")
                            st.markdown("**📝 SEO Description:**")
                            st.write(metadata_seo.get("description", ""))
                            st.markdown("**🔥 Hashtags:**")
                            st.write(" ".join(metadata_seo.get("hashtags", [])))
                            st.markdown("**💬 Pinned Comment:**")
                            st.write(metadata_seo.get("pinned_comment", ""))
                        else:
                            st.warning("Metadata SEO tidak ditemukan untuk project lama ini (dibuat sebelum pembaruan fitur SEO).")
    else:
        with st.container(border=True):
            st.info("No saved generations yet. Hit 'Generate Studio Assets' in the Home tab first.")

elif st.session_state.current_page == "Character Vault":
    spacer_left, main_content, spacer_right = st.columns([1, 2.5, 1])
    with main_content:
        st.subheader("🎭 Character Vault")
        with st.container(border=True):
            st.markdown("Gunakan **AI Auto-Blueprint** untuk mentransformasi ide karakter Anda menjadi parameter fisik AI yang hyper-detail.")
        
            char_image = st.file_uploader("Upload Character Image Reference", type=["jpg", "png", "jpeg"])
            char_name = st.text_input("Character Name")
            char_idea = st.text_area("Simple Character Idea", placeholder="e.g., Kucing oren pakai jaket cyberpunk")
        
            if st.button("✨ Auto-Generate Blueprint"):
                vault_api_key = st.session_state.get("global_api_key", "")
                if not vault_api_key or not char_idea or not char_name:
                    st.error("Please provide Global API Key (in API Input tab), Name, and Idea.")
                else:
                    with st.spinner("Generating Blueprint..."):
                        try:
                            genai.configure(api_key=vault_api_key)
                            model = genai.GenerativeModel("gemini-2.5-flash")
                            prompt_txt = f"Ubah ide karakter berikut menjadi deskripsi visual (Physical Blueprint) berbahasa Inggris yang sangat teknis, hyper-detailed, dan optimal untuk AI Video Generator (seperti Midjourney/Veo). Jangan gunakan kalimat pembuka, langsung berikan deskripsi fisiknya saja. Ide: {char_idea}"
                            res = model.generate_content(prompt_txt)
                            st.session_state['temp_blueprint'] = res.text
                            st.session_state['temp_char_name'] = char_name
                        except Exception as e:
                            st.error(f"Error: {str(e)}")

            if 'temp_blueprint' in st.session_state:
                final_blueprint = st.text_area("Final Physical Blueprint", value=st.session_state['temp_blueprint'], height=200)
                if st.button("💾 Save Character"):
                    save_character(st.session_state['temp_char_name'], final_blueprint)
                    st.success(f"Character '{st.session_state['temp_char_name']}' saved!")
                    del st.session_state['temp_blueprint']
                    del st.session_state['temp_char_name']

elif st.session_state.current_page == "Home":
    st.markdown("""<style>
[data-testid="stMainBlockContainer"] {
    background: transparent !important;
    z-index: 10;
}
[data-testid="stAppViewContainer"] {
    background-color: #060408;
}
.full-screen-overlay {
    position: fixed;
    top: 0; left: 0; right: 0; bottom: 0;
    pointer-events: none;
    z-index: 0;
    background: radial-gradient(circle at center, #1b1625 0%, #0a0810 100%);
    overflow: hidden;
}
.lux-sparkles {
    position: absolute;
    width: 100%; height: 100%;
    top: 0; left: 0;
    opacity: 0.5;
}
.s-1 {
    background-image: 
        radial-gradient(circle at 15% 50%, rgba(255, 215, 0, 0.8) 1.5px, transparent 3px),
        radial-gradient(circle at 85% 30%, rgba(255, 0, 255, 0.6) 2px, transparent 4px),
        radial-gradient(circle at 50% 80%, rgba(255, 215, 0, 0.9) 2px, transparent 4px),
        radial-gradient(circle at 30% 20%, rgba(255, 0, 255, 0.8) 1.5px, transparent 3px),
        radial-gradient(circle at 70% 60%, rgba(255, 215, 0, 0.7) 1px, transparent 2px);
    background-size: 25vw 25vh;
    animation: luxuriousDriftUp 30s linear infinite, glowPulse 5s ease-in-out infinite alternate;
}
.s-2 {
    background-image: 
        radial-gradient(circle at 25% 40%, rgba(255, 0, 255, 0.9) 1.5px, transparent 3px),
        radial-gradient(circle at 75% 70%, rgba(255, 215, 0, 0.8) 2px, transparent 4px),
        radial-gradient(circle at 60% 10%, rgba(255, 0, 255, 0.6) 1px, transparent 2px),
        radial-gradient(circle at 20% 80%, rgba(255, 215, 0, 0.9) 2px, transparent 4px),
        radial-gradient(circle at 90% 90%, rgba(255, 0, 255, 0.7) 1.5px, transparent 3px);
    background-size: 30vw 30vh;
    animation: luxuriousDriftDown 40s linear infinite, glowPulse 7s ease-in-out infinite alternate-reverse;
    opacity: 0.6;
}
.s-3 {
    background-image: 
        radial-gradient(circle at 50% 50%, rgba(255, 215, 0, 1) 2px, transparent 4px),
        radial-gradient(circle at 80% 20%, rgba(255, 0, 255, 0.8) 1.5px, transparent 3px),
        radial-gradient(circle at 10% 60%, rgba(255, 215, 0, 0.9) 2px, transparent 4px),
        radial-gradient(circle at 40% 90%, rgba(255, 0, 255, 0.5) 1px, transparent 2px);
    background-size: 35vw 35vh;
    animation: luxuriousDriftDiag 50s linear infinite, glowPulse 9s ease-in-out infinite alternate;
    opacity: 0.8;
}
@keyframes luxuriousDriftUp {
    0% { transform: translateY(0); }
    100% { transform: translateY(-25vh); }
}
@keyframes luxuriousDriftDown {
    0% { transform: translateY(0) translateX(0); }
    100% { transform: translateY(30vh) translateX(-10vw); }
}
@keyframes luxuriousDriftDiag {
    0% { transform: translate(0, 0) scale(1); }
    100% { transform: translate(-10vw, -15vh) scale(1.05); }
}
@keyframes glowPulse {
    0% { opacity: 0.3; filter: brightness(0.8); }
    100% { opacity: 1; filter: brightness(1.2); }
}
.hero-container {
    height: 80vh;
    display: flex;
    flex-direction: column;
    justify-content: center;
    align-items: center;
    background: transparent !important;
    mix-blend-mode: normal;
    border: none;
    box-shadow: none;
}
.hero-content {
    display: flex;
    flex-direction: column;
    align-items: center;
    text-shadow: 0 5px 25px rgba(0,0,0,0.8);
    z-index: 2;
}
.hero-title {
    font-size: 85px;
    font-weight: 900;
    color: white;
    margin-bottom: 0px;
    letter-spacing: 3px;
    line-height: 1;
}
.hero-tagline {
    font-size: 22px;
    color: #e2e2e2;
    letter-spacing: 6px;
    font-weight: 500;
    margin-top: 5px;
}
</style>
<div class="full-screen-overlay">
    <div class="lux-sparkles s-1"></div>
    <div class="lux-sparkles s-2"></div>
    <div class="lux-sparkles s-3"></div>
</div>
<div class="hero-container">
    <div class="hero-content">
        <div style="display: flex; align-items: center; justify-content: center; gap: 15px;">
            <svg width="65" height="65" viewBox="0 0 24 24" fill="none" stroke="white" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
                <path d="M23 7l-7 5 7 5V7z"></path>
                <rect x="1" y="5" width="15" height="14" rx="2" ry="2"></rect>
            </svg>
            <h1 class="hero-title">U.By</h1>
        </div>
        <div class="hero-tagline">SHORT STUDIO MASTER</div>
    </div>
</div>""", unsafe_allow_html=True)

elif st.session_state.current_page == "Imagine":
    spacer_left, main_content, spacer_right = st.columns([1, 4, 1])
    with main_content:
    
        with st.container(border=True):
            with st.form("generate_form"):
                topic_input = st.text_input("Video Topic", placeholder="Enter your topic (e.g., Prambanan Temple dark history)")
            
                loaded_chars = load_characters()
                actor_opts = ["None"] + list(loaded_chars.keys())
                lead_actor_input = st.selectbox("Lead Actor", options=actor_opts)
            
                style_opts = ["Anime", "Cartoon 2D", "3D Toon", "Sci-Fi", "Hyper Realistic", "Clay Realistic", "(space)"]
                visual_style_input = st.selectbox("Visual Style", options=style_opts)
            
                # 2 Nested Columns for Voice and Ratio
                sub_col1, sub_col2 = st.columns(2)
            
                with sub_col1:
                    voice_actors = {
                        "Christopher (US Male - Deep)": "en-US-ChristopherNeural",
                        "Ryan (UK Male - Professional)": "en-GB-RyanNeural",
                        "Jenny (US Female - Friendly)": "en-US-JennyNeural",
                        "Sonia (UK Female - Clear)": "en-GB-SoniaNeural"
                    }
                    voice_choice = st.selectbox("Voice Actor", options=list(voice_actors.keys()))
                
                with sub_col2:
                    ratio_opts = ["9:16", "16:9", "1:1", "2:1"]
                    ratio_input = st.selectbox("Video Ratio", options=ratio_opts)
    
                # The submit button takes the gradient styling from the CSS above
                submitted = st.form_submit_button("Generate Studio Assets", use_container_width=True)
    
    if submitted:
        api_key_input = st.session_state.get("global_api_key", "")
        if not api_key_input or not topic_input:
            st.error("Please provide both a Global API Key (in sidebar settings) and a Video Topic.")
        else:
            with st.spinner("Generating AI Narrative..."):
                try:
                    # Configure Gemini
                    genai.configure(api_key=api_key_input)
                    model = genai.GenerativeModel(
                        model_name="gemini-2.5-flash",
                        generation_config={"temperature": 0.7, "response_mime_type": "application/json"}
                    )
                
                    # 1. Visual Style Modifier Dictionary
                    visual_style_modifiers = {
                        "Anime": "Masterpiece anime style, Studio Ghibli aesthetic, vibrant colors, detailed cel-shaded animation, breathtaking scenery, cinematic lighting, 4k resolution.",
                        "Cartoon 2D": "Premium 2D cartoon animation style, clean bold lines, flat vibrant colors, fluid traditional animation aesthetic, highly detailed background, 4k.",
                        "3D Toon": "Masterpiece 3D animated film style, Pixar and Disney aesthetic, highly detailed 3D render, soft global illumination, rich textures, subsurface scattering, cinematic lighting, 8k.",
                        "Sci-Fi": "Cinematic sci-fi aesthetic, futuristic, neon accents, high-tech environments, highly detailed realistic textures, epic scale, Unreal Engine 5 render, 8k.",
                        "Hyper Realistic": "Ultra-realistic, photorealistic, shot on 35mm lens, sharp focus, insanely detailed, lifelike textures, dramatic cinematic lighting, National Geographic documentary style, 8k.",
                        "Clay Realistic": "Masterpiece photorealistic clay sculpture, handcrafted clay textures, fingerprints visible, matte finish, soft studio lighting, macro photography aesthetic, 8k.",
                        "(space)": "Masterpiece photorealistic deep space render, detailed celestial bodies, vibrant nebulas, dramatic lighting from distant stars, cinematic 4k, hyper-detailed."
                    }
                
                    selected_modifier = visual_style_modifiers.get(visual_style_input, "")
                    style_injection = f"CRITICAL VISUAL STYLE INSTRUCTION: You MUST inject the following exact phrase into the beginning or middle of every single prompt you generate: '{selected_modifier}'"

                    actor_injection = ""
                    if lead_actor_input != "None":
                        physical_blueprint = load_characters().get(lead_actor_input, "")
                        actor_injection = f"""
                    LEAD ACTOR DIRECTING RULES:
                    - You have a Lead Actor with this physical blueprint: "{physical_blueprint}"
                    - SCREEN TIME RATIO: Do NOT show the Lead Actor in every scene. Apply a 60/40 ratio. Exactly 6 scenes must feature the Lead Actor actively doing or reacting to something. The remaining 4 scenes WAJIB berupa B-Roll (environmental shots, objects, or supporting atmosphere WITHOUT the Lead Actor present) to avoid monotonous visuals.
                    - DYNAMIC MICRO-EXPRESSIONS: For every scene that features the Lead Actor, you MUST insert a strong facial expression description that matches the story's emotion (e.g., "looking shocked", "deeply saddened", "aggressively shouting") immediately before detailing their physical blueprint.
                    """
                    
                    # 2. Prompt Generation
                    prompt = f"""
                    Create a YouTube Shorts script and text-to-video prompts based on the following:
                    Topic: "{topic_input}"
                    Visual Style: "{visual_style_input}"
                    {style_injection}
                    {actor_injection}

                    Please output in JSON format with exactly the following structure:
                    {{
                        "narration": "English script here...",
                        "video_prompts": [
                            "Prompt 1...",
                            ... (exactly 10 prompts)
                        ],
                        "metadata": {{
                            "titles": ["Title 1", "Title 2", "Title 3"],
                            "description": "2-3 sentences SEO description",
                            "hashtags": ["#tag1", "#tag2", "#tag3", "#tag4", "#tag5"],
                            "pinned_comment": "Question for discussion"
                        }}
                    }}

                    Rules for "narration":
                    - Write EXACTLY 75-85 words (approx 30-40 seconds of speech).
                    - REQUIRED 3-ACT STRUCTURE:
                      1. The Hook (0-5s): Opening sentence must trigger extreme curiosity, controversy, or mystery to stop the viewer from scrolling.
                      2. The Core Fact (5-25s): Deliver mind-blowing core facts with brief explanations using an intense, dramatic storytelling tone.
                      3. The Outro & CTA (25-35s): Ask one thought-provoking question related to the topic, ending with a short Call to Action (e.g., "Tell us in the comments and subscribe for more!").
                    - PACING INSTRUCTION: You MUST use ellipses (...) frequently for dramatic pauses so the AI voiceover sounds natural and epic.

                    Rules for "video_prompts":
                    - An array of exactly 10 English text-to-video prompts.
                    - ADVANCED SEQUENTIAL EDITING (CRITICAL): Design each of the 10 prompts as a dense "multi-shot sequence" designed to fill an 8-second video generation. In a single prompt, describe 2-3 dynamic changes in camera angle using fast cuts and flash cuts.
                      - Format MUST follow this pattern: "Multi-shot sequence: [Angle 1] description, fast cut to [Angle 2] description, flash cut to [Angle 3] action."
                      - Example: "Multi-shot sequence: Wide shot of a person standing in front of an ancient store, fast cut to close-up opening the wooden door, flash cut to over-the-shoulder multi-angle, they are walking into the dimly lit store."
                    - SCENE DENSITY & SYNCHRONIZATION:
                      - Prompt 1 & 2 (Hook): Visually represent the Hook. Must be highly provocative, mysterious or shocking with fast-paced cuts.
                      - Prompt 3 to 8 (Facts): Visually represent the Core Fact. Ensure prompts are long and detailed enough so the 8-second video is full of action with no boring/static moments.
                      - Prompt 9 & 10 (CTA): Visually represent the Outro/CTA. More stable shots pulling back to allow space for text.
                    - Each prompt MUST include the multi-shot sequences, the subject matter, and the visual style instructions provided above.
                    
                    Rules for "metadata":
                    - Provide 3 clickbaity but safe YouTube Shorts titles matching the story's language.
                    - A 2-3 sentence SEO friendly description.
                    - 5-7 viral and relevant hashtags.
                    - One engaging pinned comment idea to drive discussion.
                    """
                
                    response = model.generate_content(prompt)
                    data = json.loads(response.text)
                
                    narration = data.get("narration", "")
                    raw_prompts = data.get("video_prompts", [])
                    metadata_seo = data.get("metadata", {})
                
                    # 3. Kunci Konsistensi Wajah (Wajib)
                    locked_prompts = [f"{p.strip()} --ar {ratio_input} {LOCK_TEXT}" for p in raw_prompts]

                    # File Setup
                    safe_topic = sanitize_folder_name(topic_input)
                    unique_id = str(uuid.uuid4())[:6]
                    folder_name = f"Output_{safe_topic}_{unique_id}"
                    folder_path = os.path.join("outputs", folder_name)
                    os.makedirs(folder_path, exist_ok=True)
                
                    script_path = os.path.join(folder_path, "script.txt")
                    with open(script_path, "w", encoding="utf-8") as f:
                        f.write(narration)

                    prompts_path = os.path.join(folder_path, "t2v_prompts.txt")
                    with open(prompts_path, "w", encoding="utf-8") as f:
                        for i, p in enumerate(locked_prompts, start=1):
                            f.write(f"{i}. {p}\n\n")
                        
                    # Generate Audio Using Edge-TTS
                    selected_voice_code = voice_actors[voice_choice]
                    voiceover_path = os.path.join(folder_path, "voiceover.wav")
                    asyncio.run(generate_voiceover(narration, selected_voice_code, voiceover_path))

                    # Save to Local History JSON
                    history_entry = {
                        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        "topic": topic_input,
                        "style": visual_style_input,
                        "narration": narration,
                        "prompts": locked_prompts,
                        "metadata": metadata_seo
                    }
                    save_history(history_entry)

                    # Display Outputs directly in Col 2 (Native Streamlit components)
                    st.success(f"✅ Generated into directory: outputs/{folder_name}")
                    st.audio(voiceover_path)
                
                    st.markdown("### 📋 Narrative Script")
                    st.info(narration)
                
                    st.markdown("### 🎬 Storyboard Sequences")
                    # Build full script string for export
                    export_text = f"TITLE: {topic_input}\nSTYLE: {visual_style_input}\n\n=== NARRATION ===\n{narration}\n\n=== VIDEO PROMPTS ===\n"
                
                    scene_cols = st.columns(2)
                    for i, p in enumerate(locked_prompts, start=1):
                        export_text += f"\n[SCENE {i}]\n{p}\n"
                        col_idx = (i - 1) % 2
                    
                        with scene_cols[col_idx]:
                            with st.container(border=True):
                                st.markdown(f"**Scene {i}**")
                                st.code(p, language="markdown")
                                
                    st.markdown("---")
                    with st.expander("🚀 YouTube SEO & Metadata (Ready to Upload)", expanded=True):
                        st.info("Gunakan metadata di bawah ini untuk memaksimalkan jangkauan algoritma YouTube Shorts Anda.")
                        st.markdown("**📌 Clickbait Titles:**")
                        for t in metadata_seo.get("titles", []):
                            st.markdown(f"- {t}")
                        st.markdown("**📝 SEO Description:**")
                        st.write(metadata_seo.get("description", ""))
                        st.markdown("**🔥 Hashtags:**")
                        st.write(" ".join(metadata_seo.get("hashtags", [])))
                        st.markdown("**💬 Pinned Comment:**")
                        st.write(metadata_seo.get("pinned_comment", ""))
                        
                    # Gabungkan output ke string TXT export
                    export_text += f"\n=== YOUTUBE SEO METADATA ===\n"
                    export_text += f"TITLES:\n" + "\n".join([f"- {t}" for t in metadata_seo.get("titles", [])]) + "\n\n"
                    export_text += f"DESCRIPTION:\n{metadata_seo.get('description', '')}\n\n"
                    export_text += f"HASHTAGS:\n" + " ".join(metadata_seo.get("hashtags", [])) + "\n\n"
                    export_text += f"PINNED COMMENT:\n{metadata_seo.get('pinned_comment', '')}\n"
                        
                    st.markdown("---")
                    st.download_button(
                        label="💾 Export Script to TXT",
                        data=export_text,
                        file_name="UBy_Storyboard.txt",
                        mime="text/plain",
                        use_container_width=True
                    )

                except Exception as e:
                    st.error(f"Error during generation: {str(e)}")

