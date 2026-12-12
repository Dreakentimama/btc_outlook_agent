import json
import os
from datetime import datetime
from pathlib import Path
from typing import Literal
import gspread
import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from google import genai
from google.oauth2.service_account import Credentials
from pydantic import BaseModel, Field

st.set_page_config(page_title="AI Lead & Quote Router", page_icon="⚡", layout="wide")

load_dotenv(Path(__file__).with_name(".env"))
gemini_key = os.environ.get("GEMINI_API_KEY")

# 1. Structured schema for extracted leads
class CustomerLead(BaseModel):
    customer_name: str = Field(description="Full name of the sender, or 'Unknown'")
    contact_info: str = Field(description="Phone number or email if mentioned, else 'None'")
    intent: Literal["Quote Request", "Booking", "Support", "Complaint"]
    urgency: Literal["High", "Medium", "Low"]
    requested_items_or_service: str = Field(description="Short summary of what they want")
    estimated_budget_or_qty: str = Field(description="Quantity or budget mentioned, else 'Not specified'")
    suggested_reply: str = Field(description="Polite, concise 2-sentence reply ready to send")

HEADERS = [
    "Timestamp",
    "Customer Name",
    "Contact Info",
    "Intent",
    "Urgency",
    "Requested Item / Service",
    "Budget / Qty",
    "Suggested Reply",
]

def append_to_google_sheet(creds_dict: dict, sheet_id: str, rows: list[list[str]]):
    scopes = ["https://www.googleapis.com/auth/spreadsheets"]
    creds = Credentials.from_service_account_info(creds_dict, scopes=scopes)
    gc = gspread.authorize(creds)
    worksheet = gc.open_by_key(sheet_id).sheet1

    # Add header row automatically if the sheet is blank
    if not worksheet.row_values(1):
        worksheet.append_row(HEADERS, value_input_option="USER_ENTERED")

    worksheet.append_rows(rows, value_input_option="USER_ENTERED")

# Sidebar configuration
with st.sidebar:
    st.header("1. Model Settings")
    model_choice = st.selectbox(
        "Model",
        ["gemini-3.8-flash", "gemini-3.5-flash-lite", "gemini-4-hydrogen"],
        index=0,
    )
    st.divider()
    st.header("2. Google Sheets Sync (Optional)")
    enable_sheets = st.checkbox("Sync directly to Google Sheets", value=True)
    sheet_id = st.text_input("Google Sheet ID", placeholder="Paste ID from Sheet URL")
    uploaded_json = st.file_uploader("Upload service_account.json", type=["json"])

st.title("⚡ AI Customer Inquiry → Quote & Google Sheets Router")
st.caption("Paste messy WhatsApp or email inquiries below to extract structured rows, draft replies, and sync live to Google Sheets.")

default_sample = (
    "Hi, this is David Kamau (0712-555-019). Need a quote urgently for 40 bags of DAP fertilizer and 20 drip kits delivered to Narok by Thursday.\n"
    "---\n"
    "Hello, do you have a 2-bedroom apartment available near Westlands starting next month? Budget is around 75,000 KES. Call me at 0722-555-884 - Sarah.\n"
    "---\n"
    "My last delivery had 3 damaged crates, please have someone call me back today! - Peter (peter.m@example.com)"
)

raw_input = st.text_area(
    "Customer Messages (separate multiple inquiries with --- on a new line)",
    value=default_sample,
    height=200,
)

if st.button("Process & Sync Inquiries", type="primary"):
    if not gemini_key:
        st.error("Add GEMINI_API_KEY to your .env file, then restart the app.")
        st.stop()

    messages = [m.strip() for m in raw_input.split("---") if m.strip()]
    if not messages:
        st.warning("Paste at least one customer message.")
        st.stop()

    client = genai.Client(api_key=gemini_key)
    extracted_records = []
    sheet_rows = []
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")

    with st.spinner(f"Extracting {len(messages)} inquiries with {model_choice}..."):
        for msg in messages:
            response = client.models.generate_content(
                model=model_choice,
                contents=f"Extract structured lead data and draft a reply for this customer message:\n\n{msg}",
                config={
                    "response_mime_type": "application/json",
                    "response_schema": CustomerLead,
                    "temperature": 0.2,
                },
            )
            lead: CustomerLead = response.parsed
            record = {"Timestamp": timestamp, **lead.model_dump()}
            extracted_records.append(record)
            sheet_rows.append([
                timestamp,
                lead.customer_name,
                lead.contact_info,
                lead.intent,
                lead.urgency,
                lead.requested_items_or_service,
                lead.estimated_budget_or_qty,
                lead.suggested_reply,
            ])

    df = pd.DataFrame(extracted_records)
    st.success(f"Processed {len(extracted_records)} inquiries!")
    st.dataframe(df, use_container_width=True)

    # CSV fallback download
    st.download_button(
        "Download CSV Backup",
        data=df.to_csv(index=False).encode("utf-8"),
        file_name="extracted_leads.csv",
        mime="text/csv",
    )

    # Sync to Google Sheets
    if enable_sheets:
        if not sheet_id or not uploaded_json:
            st.warning("Paste your Google Sheet ID and upload service_account.json in the sidebar to sync live.")
        else:
            try:
                creds_dict = json.load(uploaded_json)
                append_to_google_sheet(creds_dict, sheet_id.strip(), sheet_rows)
                st.success("✅ Appended rows live to Google Sheets!")
            except Exception as e:
                st.error(f"Google Sheets sync failed: {e}")