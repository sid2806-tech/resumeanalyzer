import json
import re
import google.generativeai as genai
from openai import OpenAI

class AnalyzerError(Exception):
    """Custom exception for API and analysis failures."""
    pass

def analyze_resume(
    resume_text: str,
    job_description: str,
    api_provider: str,
    api_key: str,
    model_name: str
) -> dict:
    """
    Analyzes the resume text against the job description using Gemini or OpenAI.
    
    Args:
        resume_text (str): Extracted text of the resume.
        job_description (str): Text of the job description.
        api_provider (str): 'Gemini' or 'OpenAI'.
        api_key (str): The API key for the chosen provider.
        model_name (str): The model identifier.
        
    Returns:
        dict: Parsed JSON response containing analysis results.
        
    Raises:
        AnalyzerError: If the API call fails or the response cannot be parsed.
    """
    if api_provider not in ["Demo / Mock", "Ollama (Local)"]:
        if not api_key or not api_key.strip():
            raise AnalyzerError(f"API Key is missing for {api_provider}.")
        
    if not resume_text or not resume_text.strip():
        raise AnalyzerError("Resume text is empty. Please upload a valid resume first.")
        
    if not job_description or not job_description.strip():
        raise AnalyzerError("Job Description is empty. Please enter a job description.")

    # Formulate the prompt
    prompt = f"""You are an expert ATS (Applicant Tracking System) optimizer, career coach, and professional technical recruiter.
Analyze the following Resume text against the Job Description text.

=== RESUME TEXT ===
{resume_text}

=== JOB DESCRIPTION TEXT ===
{job_description}

=== INSTRUCTIONS ===
Evaluate the candidate's alignment with the job description. Generate:
1. Overall ATS score (0-100) based on keyword matching, relevance of experience, and general structure.
2. Match percentage (0-100) representing direct alignment with core job requirements.
3. A concise summary of their fit (2-4 sentences).
4. Missing skills: Crucial hard or soft skills from the job description that are absent or poorly represented in the resume.
5. Recommended skills: Useful skills that would give the candidate an edge but aren't strictly mandatory.
6. Key strengths: 3-5 areas where the candidate excels relative to the job.
7. Key weaknesses or gaps: 2-4 areas where the candidate falls short.
8. Customized interview questions (3-5 questions) specifically tailored to verify the candidate's experience in their gap areas.

You must return a raw JSON object conforming EXACTLY to the following schema:
{{
  "ats_score": 85,
  "match_percentage": 82,
  "summary": "The candidate has strong experience in backend development but lacks cloud deployment skills...",
  "missing_skills": ["Docker", "Kubernetes", "AWS CloudFormation"],
  "recommended_skills": ["Terraform", "CI/CD Pipelines"],
  "strengths": ["Strong core Python experience", "Excellent database optimization skills", "5+ years of team leadership"],
  "weaknesses": ["No visible cloud infrastructure experience", "Limited frontend experience listed"],
  "interview_questions": [
    "Can you describe your experience deploying applications to AWS?",
    "How have you set up continuous integration pipelines in past projects?"
  ]
}}

Return ONLY the raw JSON object. Do not wrap it in markdown code blocks like ```json ... ```. Avoid any introductory or concluding text. Just return the valid JSON string.
"""

    try:
        if api_provider == "Gemini":
            return _call_gemini(api_key, model_name, prompt)
        elif api_provider == "OpenAI":
            return _call_openai(api_key, model_name, prompt)
        elif api_provider == "Ollama (Local)":
            return _call_ollama(model_name, prompt)
        elif api_provider == "Demo / Mock":
            return _generate_mock_analysis(resume_text, job_description)
        else:
            raise AnalyzerError(f"Unsupported API Provider: {api_provider}")
    except Exception as e:
        if isinstance(e, AnalyzerError):
            raise e
        raise AnalyzerError(f"Analysis failed: {str(e)}")

def _call_gemini(api_key: str, model_name: str, prompt: str) -> dict:
    """Invokes Google Gemini API and returns parsed response."""
    try:
        genai.configure(api_key=api_key)
        
        # We can configure response_mime_type to force JSON on compatible models
        generation_config = {}
        if model_name in ["gemini-1.5-flash", "gemini-1.5-pro", "gemini-2.5-flash"]:
            generation_config = {"response_mime_type": "application/json"}
            
        model = genai.GenerativeModel(
            model_name=model_name,
            generation_config=generation_config
        )
        
        response = model.generate_content(prompt)
        if not response or not response.text:
            raise AnalyzerError("Empty response received from Gemini API.")
            
        return _clean_and_parse_json(response.text)
    except Exception as e:
        raise AnalyzerError(f"Gemini API Error: {str(e)}")

def _call_openai(api_key: str, model_name: str, prompt: str) -> dict:
    """Invokes OpenAI API and returns parsed response."""
    try:
        client = OpenAI(api_key=api_key)
        
        response = client.chat.completions.create(
            model=model_name,
            messages=[
                {"role": "system", "content": "You are a helpful assistant designed to output JSON."},
                {"role": "user", "content": prompt}
            ],
            response_format={"type": "json_object"}
        )
        
        content = response.choices[0].message.content
        if not content:
            raise AnalyzerError("Empty response received from OpenAI API.")
            
        return _clean_and_parse_json(content)
    except Exception as e:
        raise AnalyzerError(f"OpenAI API Error: {str(e)}")

def _clean_and_parse_json(raw_text: str) -> dict:
    """
    Cleans up any markdown wrappers or stray characters and parses the JSON.
    """
    cleaned = raw_text.strip()
    
    # Remove markdown code blocks if the model ignored our formatting instruction
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\n", "", cleaned)
        cleaned = re.sub(r"\n```$", "", cleaned)
        cleaned = cleaned.strip()
        
    try:
        data = json.loads(cleaned)
        
        # Basic validation of expected keys to make sure they exist
        required_keys = [
            "ats_score", "match_percentage", "summary", "missing_skills",
            "recommended_skills", "strengths", "weaknesses", "interview_questions"
        ]
        
        # Ensure we have all keys, filling in default empty placeholders if missing
        for key in required_keys:
            if key not in data:
                if key in ["ats_score", "match_percentage"]:
                    data[key] = 0
                elif key in ["summary"]:
                    data[key] = ""
                else:
                    data[key] = []
                    
        return data
    except json.JSONDecodeError as e:
        raise AnalyzerError(f"Failed to parse AI response as JSON. Raw response was: {raw_text[:200]}...")


def _call_ollama(model_name: str, prompt: str) -> dict:
    """Invokes local Ollama API (using OpenAI client wrapper) and returns parsed response."""
    try:
        # Ollama local endpoint, standard port is 11434
        client = OpenAI(
            base_url="http://localhost:11434/v1",
            api_key="ollama"  # Mock key to satisfy SDK initialization
        )
        
        response = client.chat.completions.create(
            model=model_name,
            messages=[
                {"role": "system", "content": "You are a helpful assistant designed to output JSON."},
                {"role": "user", "content": prompt}
            ],
            response_format={"type": "json_object"}
        )
        
        content = response.choices[0].message.content
        if not content:
            raise AnalyzerError("Empty response received from local Ollama instance.")
            
        return _clean_and_parse_json(content)
    except Exception as e:
        raise AnalyzerError(
            f"Ollama local API error: {str(e)}\n\n"
            f"Please verify that Ollama is running locally on port 11434 "
            f"and that you have pulled the model '{model_name}' using:\n"
            f"  ollama pull {model_name}"
        )


def _generate_mock_analysis(resume_text: str, job_description: str) -> dict:
    """
    Simulates a high-quality resume analysis by parsing the text and calculating overlap.
    Allows testing the app offline or without API keys.
    """
    # A database of common skills to match against
    skills_database = [
        "python", "javascript", "java", "c++", "c#", "rust", "go", "sql", "nosql",
        "docker", "kubernetes", "aws", "azure", "gcp", "terraform", "ansible",
        "react", "angular", "vue", "node", "django", "flask", "fastapi", "spring",
        "machine learning", "deep learning", "nlp", "computer vision", "pytorch",
        "tensorflow", "scikit-learn", "pandas", "numpy", "git", "ci/cd", "agile",
        "project management", "scrum", "product management", "ui/ux", "figma",
        "html", "css", "typescript", "mongodb", "postgresql", "mysql", "redis"
    ]
    
    jd_lower = job_description.lower()
    resume_lower = resume_text.lower()
    
    jd_skills = [skill for skill in skills_database if skill in jd_lower]
    resume_skills = [skill for skill in skills_database if skill in resume_lower]
    
    if not jd_skills:
        # Fallback if no specific database skills matched in JD
        matched_skills = []
        missing_skills = ["Software Engineering Principles", "System Design", "Communication"]
        recommended_skills = ["Python", "SQL", "Git"]
        ats_score = 65
    else:
        matched_skills = [skill for skill in jd_skills if skill in resume_skills]
        missing_skills = [skill for skill in jd_skills if skill not in resume_skills]
        recommended_skills = [skill for skill in skills_database if skill not in jd_skills and skill not in resume_skills][:4]
        
        match_ratio = len(matched_skills) / len(jd_skills)
        ats_score = int(35 + match_ratio * 60)  # Score between 35 and 95
        
    match_percentage = max(ats_score - 3, 0)
    
    # Capitalize for display
    matched_skills = [s.upper() if len(s) <= 3 else s.title() for s in matched_skills]
    missing_skills = [s.upper() if len(s) <= 3 else s.title() for s in missing_skills]
    recommended_skills = [s.upper() if len(s) <= 3 else s.title() for s in recommended_skills]
    
    # Formulate responses
    if ats_score >= 80:
        summary = f"The candidate is an excellent match for this position. Their resume highlights extensive experience with core technologies like {', '.join(matched_skills[:3]) if matched_skills else 'software development'}. They align well with the overall experience level requested."
        strengths = [
            f"Strong matching technical stack including {', '.join(matched_skills[:3]) if matched_skills else 'core components'}.",
            "Relevant job history and professional resume formatting.",
            "Excellent description of project execution and delivery."
        ]
        weaknesses = [
            f"Lacks direct mention of {missing_skills[0]} in the project history." if missing_skills else "No major skill gaps identified.",
            "Could benefit from showing more quantifiable metrics (e.g. % performance increase)."
        ]
    elif ats_score >= 50:
        summary = f"The candidate is a moderate match for the role. They possess relevant background in {', '.join(matched_skills[:2]) if matched_skills else 'software engineering'}, but lack direct evidence in key areas like {', '.join(missing_skills[:2]) if missing_skills else 'cloud/container infrastructure'}."
        strengths = [
            f"Proficient in essential tools: {', '.join(matched_skills[:2]) if matched_skills else 'general programming languages'}.",
            "Clean layout with clear descriptions of past responsibilities.",
            "Transferable technical background matching the core team needs."
        ]
        weaknesses = [
            f"Missing core competencies required for the job: {', '.join(missing_skills[:3]) if missing_skills else 'specialized tools'}.",
            "Does not explicitly outline scale or team collaboration aspects."
        ]
    else:
        summary = "The candidate's resume currently has limited alignment with the job description. There are significant gaps in key technologies and target industry experience."
        strengths = [
            "Includes foundational programming and analytical experience.",
            "A well-structured resume layout with legible sections."
        ]
        weaknesses = [
            f"Significant gap in required technologies: {', '.join(missing_skills[:3]) if missing_skills else 'industry tools'}.",
            "Resume lacks details showing complex project development."
        ]
        
    interview_questions = [
        f"How have you applied {matched_skills[0]} to solve engineering challenges in the past?" if matched_skills else "Can you describe a complex programming project you worked on?",
        f"The job description mentions {missing_skills[0]}. Can you tell us about your familiarity with this or a comparable tool?" if missing_skills else "How do you go about learning new libraries or frameworks?",
        "Describe a situation where you had to collaborate under tight deadlines. How did you manage it?",
        "What are your strategies for testing code quality and ensuring performance optimization?"
    ]
    
    return {
        "ats_score": ats_score,
        "match_percentage": match_percentage,
        "summary": summary,
        "missing_skills": missing_skills[:5],
        "recommended_skills": recommended_skills[:4],
        "strengths": strengths,
        "weaknesses": weaknesses,
        "interview_questions": interview_questions
    }
