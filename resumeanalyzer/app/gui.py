import os
import json
import threading
from tkinter import filedialog, messagebox
import customtkinter as ctk

# Local imports
from app.parser import extract_text, ResumeParserError
from app.analyzer import analyze_resume, AnalyzerError
from app.reporter import generate_pdf_report

CONFIG_PATH = os.path.expanduser("~/.resume_analyzer_config.json")

class ResumeAnalyzerApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        # Define window parameters
        self.title("AI-Powered Resume Analyzer")
        self.geometry("1100x750")
        self.minsize(1000, 650)
        
        # Set theme and appearance
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        
        # State variables
        self.resume_path = ""
        self.resume_text = ""
        self.analysis_result = None
        
        # Grid layout configuration (1 row, 2 columns: Sidebar and Content)
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=0, minsize=320) # Sidebar
        self.grid_columnconfigure(1, weight=1)             # Main Content
        
        # Build UI components
        self._create_sidebar()
        self._create_main_content()
        
        # Load persisted settings
        self._load_saved_settings()

    def _create_sidebar(self):
        """Creates the left panel for API configuration and file upload."""
        sidebar = ctk.CTkFrame(self, corner_radius=0, width=320)
        sidebar.grid(row=0, column=0, sticky="nsew", padx=0, pady=0)
        sidebar.grid_rowconfigure(10, weight=1) # Push status bar to the bottom
        
        # Header Title
        title_label = ctk.CTkLabel(
            sidebar, 
            text="Resume Analyzer", 
            font=ctk.CTkFont(size=20, weight="bold")
        )
        title_label.grid(row=0, column=0, padx=20, pady=(20, 10), sticky="w")
        
        # API Config Section
        api_frame = ctk.CTkFrame(sidebar, fg_color="transparent")
        api_frame.grid(row=1, column=0, padx=20, pady=10, sticky="nsew")
        api_frame.columnconfigure(0, weight=1)
        
        api_lbl = ctk.CTkLabel(api_frame, text="API CONFIGURATION", font=ctk.CTkFont(size=12, weight="bold", slant="italic"), text_color="#7F8C8D")
        api_lbl.grid(row=0, column=0, sticky="w", pady=(0, 5))
        
        # Provider Option
        self.provider_var = ctk.StringVar(value="Gemini")
        provider_menu = ctk.CTkOptionMenu(
            api_frame, 
            values=["Gemini", "OpenAI", "Ollama (Local)", "Demo / Mock"], 
            variable=self.provider_var,
            command=self._on_provider_change
        )
        provider_menu.grid(row=1, column=0, sticky="ew", pady=5)
        
        # Model Option
        model_lbl = ctk.CTkLabel(api_frame, text="Select Model:", font=ctk.CTkFont(size=11))
        model_lbl.grid(row=2, column=0, sticky="w", pady=(5, 0))
        
        self.model_var = ctk.StringVar()
        self.model_menu = ctk.CTkOptionMenu(api_frame, variable=self.model_var)
        self.model_menu.grid(row=3, column=0, sticky="ew", pady=5)
        self._update_model_dropdown("Gemini") # Default Gemini
        
        # API Key
        key_lbl = ctk.CTkLabel(api_frame, text="API Key:", font=ctk.CTkFont(size=11))
        key_lbl.grid(row=4, column=0, sticky="w", pady=(5, 0))
        
        self.key_entry = ctk.CTkEntry(api_frame, show="*")
        self.key_entry.grid(row=5, column=0, sticky="ew", pady=5)
        
        # Checkbox to reveal key
        self.show_key_var = ctk.BooleanVar(value=False)
        show_key_cb = ctk.CTkCheckBox(
            api_frame, 
            text="Show API Key", 
            variable=self.show_key_var, 
            command=self._toggle_key_visibility,
            font=ctk.CTkFont(size=11)
        )
        show_key_cb.grid(row=6, column=0, sticky="w", pady=5)
        
        # Save settings button
        save_btn = ctk.CTkButton(
            api_frame, 
            text="Save API Settings", 
            command=self._save_settings, 
            fg_color="#34495E", 
            hover_color="#2C3E50"
        )
        save_btn.grid(row=7, column=0, sticky="ew", pady=10)
        
        # Divider Line
        divider = ctk.CTkFrame(sidebar, height=2, fg_color="#34495E")
        divider.grid(row=2, column=0, padx=20, pady=10, sticky="ew")
        
        # Document Selection Section
        doc_frame = ctk.CTkFrame(sidebar, fg_color="transparent")
        doc_frame.grid(row=3, column=0, padx=20, pady=5, sticky="nsew")
        doc_frame.columnconfigure(0, weight=1)
        
        doc_lbl = ctk.CTkLabel(doc_frame, text="RESUME UPLOAD", font=ctk.CTkFont(size=12, weight="bold", slant="italic"), text_color="#7F8C8D")
        doc_lbl.grid(row=0, column=0, sticky="w", pady=(0, 5))
        
        # Upload Button
        upload_btn = ctk.CTkButton(
            doc_frame, 
            text="Upload Resume (PDF/DOCX)", 
            command=self._upload_resume,
            fg_color="#2980B9",
            hover_color="#2471A3"
        )
        upload_btn.grid(row=1, column=0, sticky="ew", pady=5)
        
        # File Name Label
        self.file_label = ctk.CTkLabel(
            doc_frame, 
            text="No file uploaded", 
            font=ctk.CTkFont(size=11, slant="italic"),
            text_color="#95A5A6",
            wraplength=280
        )
        self.file_label.grid(row=2, column=0, sticky="w", pady=2)
        
        # Text Preview Collapsible (Text Box)
        preview_lbl = ctk.CTkLabel(doc_frame, text="Extracted Preview:", font=ctk.CTkFont(size=11))
        preview_lbl.grid(row=3, column=0, sticky="w", pady=(8, 0))
        
        self.preview_text = ctk.CTkTextbox(doc_frame, height=130, font=ctk.CTkFont(size=10))
        self.preview_text.grid(row=4, column=0, sticky="ew", pady=5)
        self.preview_text.insert("0.0", "Upload a resume to see a preview of the extracted text...")
        self.preview_text.configure(state="disabled")

    def _create_main_content(self):
        """Creates the main panel for job description input and results visualization."""
        main_panel = ctk.CTkFrame(self, fg_color="transparent")
        main_panel.grid(row=0, column=1, sticky="nsew", padx=20, pady=20)
        main_panel.grid_rowconfigure(2, weight=1) # The results section expands
        main_panel.grid_columnconfigure(0, weight=1)
        
        # 1. Job Description Input Section
        jd_frame = ctk.CTkFrame(main_panel)
        jd_frame.grid(row=0, column=0, sticky="ew", pady=(0, 15))
        jd_frame.grid_columnconfigure(0, weight=1)
        
        jd_lbl = ctk.CTkLabel(
            jd_frame, 
            text="Job Description", 
            font=ctk.CTkFont(size=14, weight="bold")
        )
        jd_lbl.grid(row=0, column=0, padx=15, pady=(10, 5), sticky="w")
        
        self.jd_text = ctk.CTkTextbox(
    jd_frame,
    height=120
)

        self.jd_text.insert("1.0", "Paste the Job Description here...")
        self.jd_text.grid(row=1, column=0, padx=15, pady=(0, 15), sticky="ew")
        
        # 2. Control Action Area (Analyze Button and Progress)
        control_frame = ctk.CTkFrame(main_panel, fg_color="transparent")
        control_frame.grid(row=1, column=0, sticky="ew", pady=(0, 15))
        control_frame.grid_columnconfigure(1, weight=1)
        
        self.analyze_btn = ctk.CTkButton(
            control_frame, 
            text="Analyze Resume", 
            command=self._start_analysis,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color="#27AE60",
            hover_color="#219653",
            height=40
        )
        self.analyze_btn.grid(row=0, column=0, padx=(0, 15), sticky="w")
        
        self.progress_bar = ctk.CTkProgressBar(control_frame)
        self.progress_bar.grid(row=0, column=1, sticky="ew", padx=10)
        self.progress_bar.configure(mode="determinate")
        self.progress_bar.set(0)
        
        self.status_lbl = ctk.CTkLabel(
            control_frame, 
            text="Ready", 
            font=ctk.CTkFont(size=12, slant="italic"),
            text_color="#95A5A6"
        )
        self.status_lbl.grid(row=0, column=2, padx=(15, 0), sticky="e")
        
        # 3. Analysis Results Tab View
        self.results_tab = ctk.CTkTabview(main_panel)
        self.results_tab.grid(row=2, column=0, sticky="nsew", pady=(0, 15))
        
        # Add Tabs
        self.tab_dash = self.results_tab.add("Dashboard")
        self.tab_skills = self.results_tab.add("Skills Analysis")
        self.tab_profile = self.results_tab.add("Profile Insights")
        self.tab_questions = self.results_tab.add("Interview Prep")
        
        # Populate tabs layout
        self._setup_dashboard_tab()
        self._setup_skills_tab()
        self._setup_profile_tab()
        self._setup_questions_tab()
        
        # 4. Footer Export Action Bar
        export_frame = ctk.CTkFrame(main_panel, fg_color="transparent")
        export_frame.grid(row=3, column=0, sticky="ew")
        export_frame.grid_columnconfigure(0, weight=1)
        
        self.export_btn = ctk.CTkButton(
            export_frame, 
            text="Export PDF Report", 
            command=self._export_report,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color="#8E44AD",
            hover_color="#7D3C98",
            state="disabled",
            height=35
        )
        self.export_btn.grid(row=0, column=1, sticky="e")

    # --- TAB SETUPS ---
    
    def _setup_dashboard_tab(self):
        self.tab_dash.grid_rowconfigure(1, weight=1)
        self.tab_dash.grid_columnconfigure(0, weight=1)
        
        # Top KPI Score widgets container
        scores_frame = ctk.CTkFrame(self.tab_dash, fg_color="transparent")
        scores_frame.grid(row=0, column=0, sticky="ew", padx=10, pady=10)
        scores_frame.grid_columnconfigure(0, weight=1)
        scores_frame.grid_columnconfigure(1, weight=1)
        
        # ATS Score Widget
        self.ats_card = ctk.CTkFrame(scores_frame, border_width=1.5, border_color="#34495E")
        self.ats_card.grid(row=0, column=0, padx=10, pady=5, sticky="nsew")
        self.ats_card.grid_columnconfigure(0, weight=1)
        
        ats_title = ctk.CTkLabel(self.ats_card, text="ATS FIT SCORE", font=ctk.CTkFont(size=11, weight="bold"))
        ats_title.grid(row=0, column=0, pady=(10, 2))
        
        self.ats_score_val = ctk.CTkLabel(self.ats_card, text="- -", font=ctk.CTkFont(size=36, weight="bold"), text_color="#BDC3C7")
        self.ats_score_val.grid(row=1, column=0, pady=(0, 10))
        
        # Match Percentage Widget
        self.match_card = ctk.CTkFrame(scores_frame, border_width=1.5, border_color="#34495E")
        self.match_card.grid(row=0, column=1, padx=10, pady=5, sticky="nsew")
        self.match_card.grid_columnconfigure(0, weight=1)
        
        match_title = ctk.CTkLabel(self.match_card, text="MATCH PERCENTAGE", font=ctk.CTkFont(size=11, weight="bold"))
        match_title.grid(row=0, column=0, pady=(10, 2))
        
        self.match_val = ctk.CTkLabel(self.match_card, text="- -", font=ctk.CTkFont(size=36, weight="bold"), text_color="#BDC3C7")
        self.match_val.grid(row=1, column=0, pady=(0, 10))
        
        # Summary Box
        summary_lbl = ctk.CTkLabel(self.tab_dash, text="Resume Fit Summary", font=ctk.CTkFont(size=13, weight="bold"))
        summary_lbl.grid(row=1, column=0, padx=15, pady=(10, 0), sticky="w")
        
        self.summary_text = ctk.CTkTextbox(self.tab_dash, font=ctk.CTkFont(size=12))
        self.summary_text.grid(row=2, column=0, padx=15, pady=(5, 15), sticky="nsew")
        self.summary_text.insert("0.0", "Run analysis to view the summary...")
        self.summary_text.configure(state="disabled")

    def _setup_skills_tab(self):
        self.tab_skills.grid_rowconfigure(1, weight=1)
        self.tab_skills.grid_columnconfigure(0, weight=1)
        self.tab_skills.grid_columnconfigure(1, weight=1)
        
        # Col 1: Missing Skills
        missing_lbl = ctk.CTkLabel(self.tab_skills, text="Missing Skills (Crucial Gaps)", font=ctk.CTkFont(size=13, weight="bold"), text_color="#E74C3C")
        missing_lbl.grid(row=0, column=0, padx=15, pady=(10, 5), sticky="w")
        
        self.missing_skills_text = ctk.CTkTextbox(self.tab_skills, font=ctk.CTkFont(size=12))
        self.missing_skills_text.grid(row=1, column=0, padx=(15, 10), pady=(0, 15), sticky="nsew")
        self.missing_skills_text.configure(state="disabled")
        
        # Col 2: Recommended Skills
        rec_lbl = ctk.CTkLabel(self.tab_skills, text="Recommended Skills (Value Add)", font=ctk.CTkFont(size=13, weight="bold"), text_color="#3498DB")
        rec_lbl.grid(row=0, column=1, padx=15, pady=(10, 5), sticky="w")
        
        self.rec_skills_text = ctk.CTkTextbox(self.tab_skills, font=ctk.CTkFont(size=12))
        self.rec_skills_text.grid(row=1, column=1, padx=(10, 15), pady=(0, 15), sticky="nsew")
        self.rec_skills_text.configure(state="disabled")

    def _setup_profile_tab(self):
        self.tab_profile.grid_rowconfigure(1, weight=1)
        self.tab_profile.grid_columnconfigure(0, weight=1)
        self.tab_profile.grid_columnconfigure(1, weight=1)
        
        # Col 1: Strengths
        str_lbl = ctk.CTkLabel(self.tab_profile, text="Candidate Strengths", font=ctk.CTkFont(size=13, weight="bold"), text_color="#2ECC71")
        str_lbl.grid(row=0, column=0, padx=15, pady=(10, 5), sticky="w")
        
        self.strengths_text = ctk.CTkTextbox(self.tab_profile, font=ctk.CTkFont(size=12))
        self.strengths_text.grid(row=1, column=0, padx=(15, 10), pady=(0, 15), sticky="nsew")
        self.strengths_text.configure(state="disabled")
        
        # Col 2: Weaknesses
        weak_lbl = ctk.CTkLabel(self.tab_profile, text="Gaps & Weaknesses", font=ctk.CTkFont(size=13, weight="bold"), text_color="#E67E22")
        weak_lbl.grid(row=0, column=1, padx=15, pady=(10, 5), sticky="w")
        
        self.weaknesses_text = ctk.CTkTextbox(self.tab_profile, font=ctk.CTkFont(size=12))
        self.weaknesses_text.grid(row=1, column=1, padx=(10, 15), pady=(0, 15), sticky="nsew")
        self.weaknesses_text.configure(state="disabled")

    def _setup_questions_tab(self):
        self.tab_questions.grid_rowconfigure(1, weight=1)
        self.tab_questions.grid_columnconfigure(0, weight=1)
        
        q_lbl = ctk.CTkLabel(self.tab_questions, text="Custom Interview Preparation Questions", font=ctk.CTkFont(size=13, weight="bold"))
        q_lbl.grid(row=0, column=0, padx=15, pady=(10, 5), sticky="w")
        
        self.questions_text = ctk.CTkTextbox(self.tab_questions, font=ctk.CTkFont(size=12))
        self.questions_text.grid(row=1, column=0, padx=15, pady=(0, 15), sticky="nsew")
        self.questions_text.configure(state="disabled")

    # --- UI INTERACTION METHODS ---

    def _on_provider_change(self, provider):
        """Triggered when user changes the API Provider dropdown."""
        self._update_model_dropdown(provider)
        
        # Enable/disable API key input based on provider selection
        if provider in ["Ollama (Local)", "Demo / Mock"]:
            self.key_entry.delete(0, "end")
            self.key_entry.configure(state="disabled")
        else:
            self.key_entry.configure(state="normal")
            # Load API keys if they exist in state or saved config
            saved_key = self.saved_settings.get(f"{provider}_api_key", "")
            self.key_entry.delete(0, "end")
            self.key_entry.insert(0, saved_key)

    def _update_model_dropdown(self, provider):
        """Updates model list based on the chosen API Provider."""
        if provider == "Gemini":
            models = ["gemini-1.5-flash", "gemini-1.5-pro", "gemini-2.5-flash"]
            default_model = "gemini-1.5-flash"
        elif provider == "OpenAI":
            models = ["gpt-4o-mini", "gpt-4o", "gpt-3.5-turbo"]
            default_model = "gpt-4o-mini"
        elif provider == "Ollama (Local)":
            models = ["llama3", "mistral", "gemma2", "phi3"]
            default_model = "llama3"
        else:  # Demo / Mock
            models = ["Mock-ATS-Model"]
            default_model = "Mock-ATS-Model"
            
        self.model_menu.configure(values=models)
        self.model_var.set(default_model)

    def _toggle_key_visibility(self):
        """Reveals or masks the API Key input characters."""
        if self.show_key_var.get():
            self.key_entry.configure(show="")
        else:
            self.key_entry.configure(show="*")

    def _upload_resume(self):
        """Opens file picker to load a PDF or DOCX file."""
        file_types = [("Resume Files (*.pdf;*.docx)", "*.pdf;*.docx"), ("All Files", "*.*")]
        selected_file = filedialog.askopenfilename(title="Select Resume", filetypes=file_types)
        
        if not selected_file:
            return
            
        self.resume_path = selected_file
        filename = os.path.basename(selected_file)
        self.file_label.configure(text=filename, text_color="#3498DB")
        
        self.status_lbl.configure(text="Extracting text...")
        self.update_idletasks()
        
        try:
            extracted = extract_text(selected_file)
            self.resume_text = extracted
            
            # Show preview
            self.preview_text.configure(state="normal")
            self.preview_text.delete("0.0", "end")
            self.preview_text.insert("0.0", extracted)
            self.preview_text.configure(state="disabled")
            
            self.status_lbl.configure(text="Resume loaded successfully.")
        except ResumeParserError as e:
            self.resume_text = ""
            self.preview_text.configure(state="normal")
            self.preview_text.delete("0.0", "end")
            self.preview_text.insert("0.0", f"Error extracting text:\n{str(e)}")
            self.preview_text.configure(state="disabled")
            
            self.file_label.configure(text="Error loading file", text_color="#E74C3C")
            self.status_lbl.configure(text="Extraction failed.")
            messagebox.showerror("Parser Error", str(e))

    def _save_settings(self):
        """Persists the API key and provider configs to ~/.resume_analyzer_config.json."""
        provider = self.provider_var.get()
        api_key = self.key_entry.get().strip()
        model = self.model_var.get()
        
        self.saved_settings[f"{provider}_api_key"] = api_key
        self.saved_settings[f"{provider}_model"] = model
        self.saved_settings["provider"] = provider
        
        try:
            with open(CONFIG_PATH, "w") as f:
                json.dump(self.saved_settings, f)
            self.status_lbl.configure(text="API settings saved locally.")
            messagebox.showinfo("Settings", "API configuration successfully saved locally!")
        except Exception as e:
            messagebox.showerror("Save Settings Error", f"Failed to save settings: {str(e)}")

    def _load_saved_settings(self):
        """Retrieves and populates configuration on startup."""
        self.saved_settings = {}
        if os.path.exists(CONFIG_PATH):
            try:
                with open(CONFIG_PATH, "r") as f:
                    self.saved_settings = json.load(f)
            except Exception:
                pass
                
        # Populate provider
        provider = self.saved_settings.get("provider", "Gemini")
        self.provider_var.set(provider)
        self._update_model_dropdown(provider)
        
        # Populate key and model
        if provider in ["Ollama (Local)", "Demo / Mock"]:
            self.key_entry.delete(0, "end")
            self.key_entry.configure(state="disabled")
        else:
            self.key_entry.configure(state="normal")
            key = self.saved_settings.get(f"{provider}_api_key", "")
            self.key_entry.delete(0, "end")
            self.key_entry.insert(0, key)
        
        saved_model = self.saved_settings.get(f"{provider}_model", "")
        if saved_model in self.model_menu.cget("values"):
            self.model_var.set(saved_model)

    def _start_analysis(self):
        """Validates inputs and triggers background analysis thread."""
        # 1. Validation Checks
        provider = self.provider_var.get()
        api_key = self.key_entry.get().strip()
        model_name = self.model_var.get()
        jd_content = self.jd_text.get("0.0", "end").strip()
        
        if provider not in ["Ollama (Local)", "Demo / Mock"] and not api_key:
            messagebox.showerror("Configuration Error", f"Please input the API Key for {provider} in the Sidebar.")
            return
            
        if not self.resume_text:
            messagebox.showerror("Input Error", "Please upload a valid PDF/DOCX Resume first.")
            return
            
        if not jd_content:
            messagebox.showerror("Input Error", "Please paste or write a Job Description to analyze against.")
            return
            
        # UI updates during processing
        self.status_lbl.configure(text="Analyzing...")
        self.analyze_btn.configure(state="disabled")
        self.progress_bar.configure(mode="indeterminate")
        self.progress_bar.start()
        
        # Run background thread
        threading.Thread(
            target=self._run_background_analysis,
            args=(self.resume_text, jd_content, provider, api_key, model_name),
            daemon=True
        ).start()

    def _run_background_analysis(self, resume_text, jd, provider, api_key, model_name):
        """Runs the API analysis execution off the main UI thread."""
        try:
            result = analyze_resume(
                resume_text=resume_text,
                job_description=jd,
                api_provider=provider,
                api_key=api_key,
                model_name=model_name
            )
            self.after(0, self._on_analysis_success, result)
        except AnalyzerError as e:
            self.after(0, self._on_analysis_failure, str(e))

    def _on_analysis_success(self, result):
        """Callback triggered on successful background analysis."""
        self.analysis_result = result
        self.progress_bar.stop()
        self.progress_bar.configure(mode="determinate")
        self.progress_bar.set(1.0)
        self.analyze_btn.configure(state="normal")
        self.export_btn.configure(state="normal")
        self.status_lbl.configure(text="Analysis complete!")
        
        # Update Dashboard Widgets
        ats_val = result.get("ats_score", 0)
        self.ats_score_val.configure(text=f"{ats_val}/100")
        if ats_val >= 80:
            self.ats_card.configure(border_color="#2ECC71") # Green
            self.ats_score_val.configure(text_color="#2ECC71")
        elif ats_val >= 50:
            self.ats_card.configure(border_color="#F39C12") # Orange
            self.ats_score_val.configure(text_color="#F39C12")
        else:
            self.ats_card.configure(border_color="#E74C3C") # Red
            self.ats_score_val.configure(text_color="#E74C3C")
            
        match_val = result.get("match_percentage", 0)
        self.match_val.configure(text=f"{match_val}%")
        if match_val >= 80:
            self.match_card.configure(border_color="#27AE60")
            self.match_val.configure(text_color="#27AE60")
        elif match_val >= 50:
            self.match_card.configure(border_color="#E67E22")
            self.match_val.configure(text_color="#E67E22")
        else:
            self.match_card.configure(border_color="#C0392B")
            self.match_val.configure(text_color="#C0392B")
            
        # Update Summary
        self.summary_text.configure(state="normal")
        self.summary_text.delete("0.0", "end")
        self.summary_text.insert("0.0", result.get("summary", ""))
        self.summary_text.configure(state="disabled")
        
        # Update Gaps (Missing / Recommended Skills)
        self.missing_skills_text.configure(state="normal")
        self.missing_skills_text.delete("0.0", "end")
        m_skills = result.get("missing_skills", [])
        if m_skills:
            self.missing_skills_text.insert("0.0", "\n".join([f"• {s}" for s in m_skills]))
        else:
            self.missing_skills_text.insert("0.0", "None identified!")
        self.missing_skills_text.configure(state="disabled")
        
        self.rec_skills_text.configure(state="normal")
        self.rec_skills_text.delete("0.0", "end")
        r_skills = result.get("recommended_skills", [])
        if r_skills:
            self.rec_skills_text.insert("0.0", "\n".join([f"• {s}" for s in r_skills]))
        else:
            self.rec_skills_text.insert("0.0", "None identified!")
        self.rec_skills_text.configure(state="disabled")
        
        # Update Profile Gaps (Strengths / Weaknesses)
        self.strengths_text.configure(state="normal")
        self.strengths_text.delete("0.0", "end")
        strengths = result.get("strengths", [])
        if strengths:
            self.strengths_text.insert("0.0", "\n".join([f"• {s}" for s in strengths]))
        else:
            self.strengths_text.insert("0.0", "None identified!")
        self.strengths_text.configure(state="disabled")
        
        self.weaknesses_text.configure(state="normal")
        self.weaknesses_text.delete("0.0", "end")
        weaknesses = result.get("weaknesses", [])
        if weaknesses:
            self.weaknesses_text.insert("0.0", "\n".join([f"• {s}" for s in weaknesses]))
        else:
            self.weaknesses_text.insert("0.0", "None identified!")
        self.weaknesses_text.configure(state="disabled")
        
        # Update Interview Prep Tab
        self.questions_text.configure(state="normal")
        self.questions_text.delete("0.0", "end")
        questions = result.get("interview_questions", [])
        if questions:
            self.questions_text.insert("0.0", "\n\n".join([f"Q{i+1}: {q}" for i, q in enumerate(questions)]))
        else:
            self.questions_text.insert("0.0", "No preparation questions generated.")
        self.questions_text.configure(state="disabled")
        
        # Auto focus Dashboard tab
        self.results_tab.set("Dashboard")

    def _on_analysis_failure(self, error_message):
        """Callback triggered on analysis background exception."""
        self.progress_bar.stop()
        self.progress_bar.configure(mode="determinate")
        self.progress_bar.set(0)
        self.analyze_btn.configure(state="normal")
        self.status_lbl.configure(text="Analysis failed.")
        messagebox.showerror("Analysis Error", error_message)

    def _export_report(self):
        """Saves a beautiful ReportLab PDF document of the analysis details."""
        if not self.analysis_result:
            messagebox.showerror("Error", "No analysis content available to export.")
            return
            
        file_types = [("PDF Document (*.pdf)", "*.pdf")]
        output_file = filedialog.asksaveasfilename(
            title="Save PDF Report",
            defaultextension=".pdf",
            filetypes=file_types,
            initialfile="Resume_Analysis_Report.pdf"
        )
        
        if not output_file:
            return
            
        self.status_lbl.configure(text="Exporting PDF...")
        self.update_idletasks()
        
        try:
            generate_pdf_report(
                analysis_data=self.analysis_result,
                resume_name=os.path.basename(self.resume_path) if self.resume_path else "Uploaded Resume",
                output_path=output_file,
                api_provider=self.provider_var.get(),
                model_name=self.model_var.get()
            )
            self.status_lbl.configure(text="PDF report generated!")
            messagebox.showinfo("Export Successful", f"PDF report successfully saved to:\n{output_file}")
        except Exception as e:
            self.status_lbl.configure(text="PDF generation failed.")
            messagebox.showerror("Export Error", f"Failed to build PDF report: {str(e)}")
