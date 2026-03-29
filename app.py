import streamlit as st
from groq import Groq
from supabase import create_client, Client

# --- إعدادات الصفحة ---
st.set_page_config(page_title="ZAOUJAL AI", page_icon="💀", layout="wide")
st.markdown("""
    <style>
    .stApp { background-color: #000000; color: #ffffff; font-family: 'Courier New', monospace; }
    [data-testid="stSidebar"] { background-color: #080808; border-right: 1px solid #1a1a1a; }
    </style>
    """, unsafe_allow_html=True)

# --- الاتصال بالخدمات ---
try:
    groq_client = Groq(api_key=st.secrets["GROQ_API_KEY"])
    supabase: Client = create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_SERVICE_KEY"])
except Exception:
    st.error("SYSTEM HALTED: Missing API Keys in Secrets.")
    st.stop()

# --- إدارة الجلسة (Session State) ---
if "user_email" not in st.session_state:
    st.session_state.user_email = None
if "pro_credits" not in st.session_state:
    st.session_state.pro_credits = 0
if "messages" not in st.session_state:
    st.session_state.messages = []

# --- الشريط الجانبي: نظام الدخول/التسجيل ---
st.sidebar.title("💀 ZAOUJAL OPS")

if not st.session_state.user_email:
    auth_mode = st.sidebar.radio("ACCESS GATE", ["Login", "Register"])
    email = st.sidebar.text_input("EMAIL", placeholder="ahmad@example.com").strip()
    password = st.sidebar.text_input("PASSWORD", type="password")
    
    if st.sidebar.button("EXECUTE"):
        if not email or not password:
            st.sidebar.error("FIELDS REQUIRED.")
        else:
            if auth_mode == "Register":
                # التحقق من وجود المستخدم
                check = supabase.table("zaoujal_users").select("*").eq("email", email).execute()
                if check.data:
                    st.sidebar.error("USER ALREADY EXISTS.")
                else:
                    supabase.table("zaoujal_users").insert({"email": email, "password": password, "pro_credits": 10}).execute()
                    st.sidebar.success("REGISTERED. PLEASE LOGIN.")
            
            elif auth_mode == "Login":
                user_data = supabase.table("zaoujal_users").select("*").eq("email", email).eq("password", password).execute()
                if user_data.data:
                    st.session_state.user_email = user_data.data[0]["email"]
                    st.session_state.pro_credits = user_data.data[0]["pro_credits"]
                    st.rerun()
                else:
                    st.sidebar.error("INVALID CREDENTIALS.")
    st.stop()

# --- واجهة النظام بعد الدخول ---
st.sidebar.success(f"LOGGED IN: {st.session_state.user_email}")
st.sidebar.markdown(f"**PRO CREDITS:** `{st.session_state.pro_credits}/10`")

if st.sidebar.button("LOGOUT"):
    st.session_state.user_email = None
    st.session_state.messages = []
    st.rerun()

st.sidebar.divider()
mode = st.sidebar.radio("SELECT DOCTRINE:", ["Business Auditor", "Idea Shredder", "Plan Sniper", "Fun Roast"])

is_pro = mode in ["Business Auditor", "Idea Shredder"]
model_name = "llama-3.1-70b-versatile" if is_pro else "llama-3.3-70b-versatile"

prompts = {
    "Business Auditor": "You are a cynical CFO. Focus on financial ruin and market failure. Be brutally honest.",
    "Idea Shredder": "You are a High-IQ Contrarian. Shred assumptions with pure logic.",
    "Plan Sniper": "Military precision. Find the waste in this plan.",
    "Fun Roast": "Exhausted VC. Be sarcastic, witty, and deeply unimpressed."
}

# --- عرض المحادثة ---
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if prompt := st.chat_input("SUBMIT LOGIC FOR DESTRUCTION..."):
    if is_pro and st.session_state.pro_credits <= 0:
        st.error("PRO CREDITS DEPLETED. USE FAST MODES.")
    else:
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            res = groq_client.chat.completions.create(
                model=model_name,
                messages=[{"role": "system", "content": prompts[mode]}] + 
                         [{"role": m["role"], "content": m["content"]} for m in st.session_state.messages[-6:]]
            )
            full_res = res.choices[0].message.content
            st.markdown(full_res)
            
            # تحديث الداتابيز
            if is_pro:
                new_credits = st.session_state.pro_credits - 1
                supabase.table("zaoujal_users").update({"pro_credits": new_credits}).eq("email", st.session_state.user_email).execute()
                st.session_state.pro_credits = new_credits
            
            supabase.table("zaoujal_logs").insert({
                "user_email": st.session_state.user_email, "mode": mode, "prompt": prompt, "response": full_res
            }).execute()

        st.session_state.messages.append({"role": "assistant", "content": full_res})
        st.rerun()
