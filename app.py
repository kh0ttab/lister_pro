import streamlit as st
import google.generativeai as genai
import json
import pandas as pd
from PIL import Image

# Configure the Streamlit page
st.set_page_config(page_title="SmartList Pro", page_icon="🛍️", layout="wide")

st.title("🛍️ SmartList Pro - eBay Seller Tools")
st.markdown("Upload a product image to auto-generate an SEO-optimized eBay listing.")

# --- API Key Setup ---
# securely fetches the API key from Streamlit's Secret Manager
api_key = st.secrets.get("GEMINI_API_KEY", "")

if not api_key:
    st.warning("⚠️ Please set your GEMINI_API_KEY in Streamlit Cloud Secrets to use the AI generator.")
else:
    genai.configure(api_key=api_key)

# --- Session State Initialization ---
if "listing_data" not in st.session_state:
    st.session_state.listing_data = None

# UI Layout: Two columns (Left for Upload, Right for Editor/Preview)
col1, col2 = st.columns([1, 2])

with col1:
    st.subheader("1. Product Image")
    uploaded_file = st.file_uploader("Upload an image (PNG, JPG)", type=["png", "jpg", "jpeg"])
    
    if uploaded_file is not None:
        image = Image.open(uploaded_file)
        st.image(image, caption="Uploaded Image", use_container_width=True)
        
        if st.button("✨ Auto-Generate Listing", use_container_width=True, type="primary"):
            if not api_key:
                st.error("Missing API Key. Please add it to your secrets.")
            else:
                with st.spinner("Analyzing item and checking market prices..."):
                    try:
                        # Initialize Gemini Vision model
                        model = genai.GenerativeModel("gemini-1.5-flash")
                        
                        prompt = """
                        You are an expert, top-rated eBay seller. Analyze this image of an item I want to sell.
                        Generate a highly optimized, professional eBay listing for it.
                        1. Title must be under 80 characters and rich in SEO keywords.
                        2. Estimate a competitive, realistic selling price in USD based on current market values.
                        3. Determine the best eBay category.
                        4. Write a persuasive, detailed description (using basic HTML formatting like <p>, <ul>, <li>, <strong>).
                        5. Extract relevant Item Specifics (Brand, Color, Material, Size, etc. whatever is visible or likely).
                        6. Estimate the condition.
                        
                        Output STRICTLY valid JSON with the following structure:
                        {
                            "title": "...",
                            "price": 0.00,
                            "category": "...",
                            "description": "...",
                            "condition": "...",
                            "itemSpecifics": [{"name": "...", "value": "..."}]
                        }
                        """
                        
                        # Call API
                        response = model.generate_content([prompt, image])
                        
                        # Extract and parse JSON from response
                        json_str = response.text.strip()
                        if json_str.startswith("```json"):
                            json_str = json_str.split("```json")[1].split("```")[0].strip()
                        elif json_str.startswith("```"):
                            json_str = json_str.split("```")[1].split("```")[0].strip()
                            
                        listing_data = json.loads(json_str)
                        st.session_state.listing_data = listing_data
                        
                    except Exception as e:
                        st.error(f"Failed to generate listing. Ensure the image is clear. Error: {e}")

with col2:
    st.subheader("2. Listing Details")
    
    if st.session_state.listing_data:
        data = st.session_state.listing_data
        
        tab1, tab2 = st.tabs(["✏️ Edit Details", "👁️ eBay Preview"])
        
        # --- EDIT TAB ---
        with tab1:
            title = st.text_input("Listing Title (Max 80 chars)", value=data.get("title", ""), max_chars=80)
            
            col_a, col_b = st.columns(2)
            with col_a:
                price = st.number_input("Suggested Price (USD)", value=float(data.get("price", 0.0)), step=1.0)
            with col_b:
                conditions = ["New with tags", "New without tags", "New with defects", "Pre-owned", "Used", "For parts or not working"]
                safe_condition = data.get("condition", "Pre-owned")
                if safe_condition not in conditions:
                    safe_condition = "Pre-owned"
                condition = st.selectbox("Condition", conditions, index=conditions.index(safe_condition))
            
            category = st.text_input("eBay Category Path", value=data.get("category", ""))
            
            st.write("**Item Specifics**")
            # Use Streamlit's data_editor to allow adding/removing item specifics
            df_specs = pd.DataFrame(data.get("itemSpecifics", [{"name": "", "value": ""}]))
            edited_specs = st.data_editor(df_specs, num_rows="dynamic", use_container_width=True)
            
            description = st.text_area("HTML Description", value=data.get("description", ""), height=250)
            
            if st.button("💾 Publish to eBay Store", type="primary"):
                st.success("Listing Successfully Published! (Simulation)")
        
        # --- PREVIEW TAB ---
        with tab2:
            st.caption(category)
            st.markdown(f"## {title}")
            
            p_col1, p_col2 = st.columns([1, 2])
            with p_col1:
                st.image(image, use_container_width=True)
            with p_col2:
                st.markdown(f"**Condition:** {condition}")
                st.markdown(f"### US **${price:.2f}**")
                st.button("Buy It Now", type="primary", disabled=True)
            
            st.divider()
            st.markdown("### Item specifics")
            for _, row in edited_specs.iterrows():
                if row['name'] and row['value']:
                    st.markdown(f"- **{row['name']}**: {row['value']}")
                    
            st.divider()
            st.markdown("### Description")
            st.markdown(description, unsafe_allow_html=True)
            
    else:
        st.info("Upload an image and click 'Auto-Generate Listing' to see the details here.")