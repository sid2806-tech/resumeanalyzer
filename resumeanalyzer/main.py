import sys
from app.gui import ResumeAnalyzerApp

def main():
    """
    Main entry point for the Resume Analyzer application.
    Instantiates the CustomTkinter GUI window and starts the event loop.
    """
    try:
        app = ResumeAnalyzerApp()
        app.mainloop()
    except Exception as e:
        print(f"Error starting the Resume Analyzer GUI application: {str(e)}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
