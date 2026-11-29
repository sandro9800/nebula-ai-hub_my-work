# lecture-06

Image generator and multi-provider AI chat (OpenAI, NVIDIA, Gemini). Needs API keys in a `.env` file inside this folder.

## Files

- `main.py` - original OpenAI image generator
- `main_improved.py` - flat, commented version of the image generator
- `main_ai.py` - terminal chat with OpenAI, NVIDIA and Gemini
- `improved/` - larger structured rewrite (see its README)
- `images/` - generated images

## Run

From the repository root:

```bash
pip install -r requirements.txt
python lectures/lecture-06/main_improved.py
```
