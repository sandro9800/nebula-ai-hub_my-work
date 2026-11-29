# lecture-07

Chat with memory and a system prompt: a customer-support bot that remembers earlier questions. Needs `OPENAI_API_KEY` in a `.env` file.

## Files

- `main.py` - original lecture code (with the commented file-based memory idea)
- `main_improved.py` - same bot, uncommented and working
- `memory.txt` - file used by the file-based memory idea

## Run

From the repository root:

```bash
pip install -r requirements.txt
python lectures/lecture-07/main_improved.py
```
