# AI Lead & Quote Router

A Streamlit app that turns messy customer messages into organised leads using Gemini, with draft replies, CSV download and optional Google Sheets sync.

## How it works

1. Paste one or more messages, separated by `---`.
2. Gemini extracts the name, contact, intent, urgency, request and budget or quantity from each, and drafts a reply.
3. The results appear in a table that you can download as CSV.
4. If Sheets sync is set up, the rows are also added to your Google Sheet.

## Setup

You need Python 3 and a [Gemini API key](https://aistudio.google.com/apikey). From the project folder:

```
python -m pip install -r requirements.txt
```

Create a file called `.env`:

```
GEMINI_API_KEY=your-key-here
```

Make sure `.env` is listed in `.gitignore`. Never commit your key.

## Run

```
streamlit run lead_router.py
```

Choose a model in the sidebar, edit the sample messages and click **Process & Sync Inquiries**.

## Google Sheets (optional)

Untick **Sync directly to Google Sheets** to skip this. To use it:

1. In Google Cloud, enable the Google Sheets API.
2. Create a service account and download its JSON key.
3. Share your Sheet with the service account's email as an editor.
4. In the sidebar, paste the Sheet ID and upload the JSON file.

Keep the JSON key outside the repository, or add it to `.gitignore`.

## Limitations

- The model can misread a message. Check every draft before sending it.
- It does not check prices or stock.
- Each message uses one API request, so free tier limits run out quickly.
- An error on one message stops the whole batch.
- Text is written to Sheets as if typed, and exported to CSV unfiltered, so a crafted message could inject a formula. Do not use it on untrusted messages until this is fixed.
- Messages are sent to Google. On the free tier they may be used to improve Google's products, so use made-up data.