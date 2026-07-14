# AI-Powered Resume Analyzer

A modern desktop application built in Python that utilizes LLMs (Google Gemini or OpenAI GPT) to compare a candidate's resume (PDF or DOCX) with a job description. It generates comprehensive feedback including an ATS score, strengths, weaknesses, missing skills, recommended skills, and tailored interview questions. The final report can be exported as a beautiful PDF.

## Features

- **Multi-Format Parsing**: Extracts text from `.pdf` and `.docx` resumes (including tables inside Word files).
- **AI-Powered Comparison**: Integrates with both **Google Gemini** and **OpenAI GPT** models.
- **Rich Analytics**:
  - Overall Match Percentage & ATS Score out of 100
  - Detailed Resume Summary
  - Bulleted list of Strengths and Weaknesses
  - Missing and Recommended Skills
  - Tailored Interview Questions based on resume gaps
- **Modern Dark UI**: Utilizes `CustomTkinter` for a professional, native dark mode experience with a sidebar configuration panel, dynamic progress bar indicator, and clean tabbed results.
- **Secure Configuration**: Enter API keys in the GUI and save them locally so you don't have to enter them every time.
- **PDF Export**: Generates a clean, professional PDF report of the full analysis.

## Project Structure

```text
resumeanalyzer/
├── main.py                     # App entry point
├── requirements.txt            # Python dependencies
├── README.md                   # Documentation
└── app/
    ├── __init__.py
    ├── gui.py                  # CustomTkinter GUI layout & widgets
    ├── parser.py               # Resume text extraction (PDF, DOCX)
    ├── analyzer.py             # API connections (Gemini / OpenAI)
    └── reporter.py             # PDF report builder using ReportLab
```

## Installation

1. **Clone or Download** the repository to your local machine.
2. Ensure you have **Python 3.8** or newer installed.
3. Open a terminal (Command Prompt, PowerShell, or Bash) in the project root folder.
4. Install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

1. Start the application:
   ```bash
   python main.py
   ```
2. **Configure API Settings** (in the Left Sidebar):
   - Choose your API Provider: **Gemini**, **OpenAI**, **Ollama (Local)**, or **Demo / Mock**.
   - If using **Gemini** or **OpenAI**, input your API Key.
   - If using **Ollama (Local)**, make sure Ollama is running locally on port 11434 with your selected model pulled (e.g. `ollama pull llama3`). No API key is required.
   - If using **Demo / Mock**, no API Key or local server is required. It performs a mock keywords-matching analysis instantly (perfect for testing layout and export offline).
   - Select the desired model.
   - Click **Save Settings** to persist the keys locally in a safe config file.
3. **Load Resume**:
   - Click **Upload Resume** to select a `.pdf` or `.docx` file. The text will be extracted automatically.
4. **Input Job Description**:
   - Paste the job description text into the Job Description field.
5. **Analyze**:
   - Click **Analyze Resume**. A progress bar will show the progress.
   - Once completed, the analysis tabs (Dashboard, Skills, Profile, Interview Questions) will populate.
6. **Export**:
   - Click **Export PDF Report** to save a detailed, formatted report.
