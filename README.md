# Data Detective

    cd data-detective
    python -m venv venv
    source venv/bin/activate        # Windows: venv\Scripts\activate
    pip install -r requirements.txt
    cp .env.example .env            # Windows: copy .env.example .env
    uvicorn backend.main:app --reload

Open http://127.0.0.1:8000 and upload sample.csv.

- Case files work without an API key. Chat needs OPENAI_API_KEY and OPENAI_MODEL in .env.
- Chat sends column names, 3 sample rows and query results to OpenAI. Don't upload private data.
