# lecture-10

Function calling with the OpenAI Responses API: the model asks for a `get_horoscope` tool, our code runs it and sends the result back. Needs `OPENAI_API_KEY` in a `.env` file.

## Files

- `main.py` - original lecture code (the tool is a function)
- `main_improved.py` - same flow as `main.py`, flat script with short comments and no functions
- `requirements.txt` - `openai` and `python-dotenv` (the root `requirements.txt` covers them too)

## Run

From the repository root:

```bash
pip install -r requirements.txt
python lectures/lecture-10/main_improved.py
```
