import streamlit as st
from google import genai
from pymongo import MongoClient
from datetime import datetime
import os
import pandas as pd
import smtplib
from email.mime.text import MIMEText

# =========================
# CONFIGURATION
# =========================

# Replace with your Gemini API Key
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "AIzaSyDCwycgwJXZ8DbtvkdROl2fn8DvlD2YeMI")

# Replace with your MongoDB Atlas URL
MONGO_URI = "mongodb+srv://codenixia_db:codenixia_db@vaibhav.ct2uz8s.mongodb.net/?appName=vaibhav"

# Optional Email Automation
SMTP_EMAIL = "your_email@gmail.com"
SMTP_PASSWORD = "your_app_password"

# =========================
# PAGE CONFIG
# =========================

st.set_page_config(
    page_title="AI Business Automation Assistant",
    page_icon="🤖",
    layout="wide"
)

# =========================
# GEMINI CONFIG
# =========================

gemini_client = genai.Client(api_key=GEMINI_API_KEY)
MODEL_NAME = "gemini-2.0-flash"

# =========================
# DATABASE CONNECTION
# =========================

mongo_client = MongoClient(MONGO_URI)

db = mongo_client["business_ai"]

leads_collection = db["leads"]

chat_collection = db["chat_history"]

# =========================
# FUNCTIONS
# =========================

def ask_gemini(prompt):
    try:
        system_prompt = f"""
        You are a professional AI Business Assistant.

        Your tasks:
        - Answer business questions
        - Answer internship/course queries
        - Be concise and professional

        User Question:
        {prompt}
        """

        response = gemini_client.models.generate_content(
            model=MODEL_NAME,
            contents=system_prompt,
        )

        return response.text

    except Exception as e:
        return f"Error: {e}"


def save_lead(name, email, phone, course, message):

    data = {
        "name": name,
        "email": email,
        "phone": phone,
        "course": course,
        "message": message,
        "created_at": datetime.now()
    }

    leads_collection.insert_one(data)


def send_email(name, email):

    try:
        subject = "Thank You for Contacting Us"

        body = f"""
        Hello {name},

        Thank you for your interest.

        Our team will contact you shortly.

        Regards,
        AI Business Assistant
        """

        msg = MIMEText(body)

        msg["Subject"] = subject
        msg["From"] = SMTP_EMAIL
        msg["To"] = email

        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.login(SMTP_EMAIL, SMTP_PASSWORD)

        server.sendmail(SMTP_EMAIL, email, msg.as_string())

        server.quit()

        return True

    except Exception as e:
        st.error(f"Email Error: {e}")
        return False


def get_leads():

    data = list(leads_collection.find())

    if data:
        for item in data:
            item["_id"] = str(item["_id"])

    return pd.DataFrame(data)


# =========================
# SIDEBAR
# =========================

st.sidebar.title("🤖 AI Assistant")

menu = st.sidebar.radio(
    "Navigation",
    [
        "AI Chatbot",
        "Lead Capture",
        "Admin Dashboard"
    ]
)

st.sidebar.markdown("---")
st.sidebar.info("AI-Powered Business Automation Assistant")

# =========================
# AI CHATBOT
# =========================

if menu == "AI Chatbot":

    st.title("🤖 AI Business Chatbot")

    st.write("Ask any business or course-related questions.")

    if "messages" not in st.session_state:
        st.session_state.messages = []

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    user_input = st.chat_input("Type your message...")

    if user_input:

        st.session_state.messages.append({
            "role": "user",
            "content": user_input
        })

        with st.chat_message("user"):
            st.markdown(user_input)

        ai_response = ask_gemini(user_input)

        st.session_state.messages.append({
            "role": "assistant",
            "content": ai_response
        })

        with st.chat_message("assistant"):
            st.markdown(ai_response)

        # Save chat history
        chat_collection.insert_one({
            "question": user_input,
            "response": ai_response,
            "created_at": datetime.now()
        })

# =========================
# LEAD CAPTURE
# =========================

elif menu == "Lead Capture":

    st.title("📋 Lead Capture Form")

    with st.form("lead_form"):

        name = st.text_input("Full Name")

        email = st.text_input("Email")

        phone = st.text_input("Phone Number")

        course = st.selectbox(
            "Interested Course",
            [
                "AI & LLM",
                "Python",
                "React",
                "Java Fullstack",
                "Data Science",
                "Automation"
            ]
        )

        message = st.text_area("Message")

        submitted = st.form_submit_button("Submit")

        if submitted:

            if name and email:

                save_lead(
                    name,
                    email,
                    phone,
                    course,
                    message
                )

                # AI Lead Summary
                lead_prompt = f"""
                Analyze this lead:

                Name: {name}
                Course: {course}
                Message: {message}

                Give short business summary.
                """

                ai_summary = ask_gemini(lead_prompt)

                st.success("Lead Submitted Successfully!")

                st.subheader("🤖 AI Lead Summary")

                st.info(ai_summary)

                # Email Automation
                send_email(name, email)

                st.success("📧 Confirmation Email Sent")

            else:
                st.error("Please fill required fields.")

# =========================
# ADMIN DASHBOARD
# =========================

elif menu == "Admin Dashboard":

    st.title("📊 Admin Dashboard")

    df = get_leads()

    total_leads = len(df)

    col1, col2 = st.columns(2)

    with col1:
        st.metric("Total Leads", total_leads)

    with col2:
        st.metric("Database Status", "Connected")

    st.markdown("---")

    st.subheader("📋 Lead Data")

    if not df.empty:

        st.dataframe(df, use_container_width=True)

        csv = df.to_csv(index=False).encode("utf-8")

        st.download_button(
            "⬇ Download CSV",
            csv,
            "leads.csv",
            "text/csv"
        )

    else:
        st.warning("No leads found.")

# =========================
# FOOTER
# =========================

st.markdown("---")

st.caption("Built with Streamlit + Gemini + MongoDB")
