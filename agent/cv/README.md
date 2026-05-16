# Your CV goes here

Place your CV as a PDF file in this folder and name it **`your_cv.pdf`**:

```
agent/cv/your_cv.pdf
```

The agent will upload this exact file every time LinkedIn asks for a resume.

Constraints:
- PDF format (DOC/DOCX also work, but PDF is most reliable)
- Maximum 2 MB (LinkedIn limit on most modals)

After placing your CV here, run the parser to pre-fill `profile.json`:

```bash
python parse_cv.py
```
