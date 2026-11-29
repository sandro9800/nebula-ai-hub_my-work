# lecture-08

Structured outputs with pydantic and a small chatbot project. Needs `OPENAI_API_KEY` in a `.env` file.

## Files

- `chain_of_thoughts.py` - step-by-step math answer parsed into pydantic models
- `validations.py` - quiz bot that returns text and a grade as a pydantic model
- `theater_ticket_system.py` - theater ticket chatbot with a seat map and demo checkout (no real payment)

## Run

From the repository root:

```bash
pip install -r requirements.txt
python lectures/lecture-08/theater_ticket_system.py
```
