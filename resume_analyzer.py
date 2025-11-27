import fitz
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
import re


@dataclass
class ResumeData:
    """Structured resume information"""
    skills: List[str]
    education: Dict[str, str]
    experience: List[Dict[str, str]]
    projects: List[Dict[str, str]]
    certifications: List[str]
    raw_text: str
    summary: str


class ResumeAnalyzer:
    """Handles resume text extraction and matching analysis"""

    def __init__(self, llm_manager=None):
        self.llm_manager = llm_manager

    @staticmethod
    def extract_text_from_pdf(pdf_path: str) -> str:
        """Extract raw text from PDF resume efficiently"""
        try:
            doc = fitz.open(pdf_path)
            text = ""
            for page in doc:
                text += page.get_text()
            return text
        except Exception as e:
            raise Exception(f"Failed to extract text from PDF: {e}")

    def parse_resume(self, resume_path: str) -> ResumeData:
        """Parse resume and extract structured data"""
        # Extract raw text
        if resume_path.lower().endswith('.pdf'):
            raw_text = self.extract_text_from_pdf(resume_path)
        else:
            with open(resume_path, 'r', encoding='utf-8') as f:
                raw_text = f.read()

        if not raw_text:
            raise ValueError("Could not extract text from resume")

        # Use LLM to structure the resume data if available
        if self.llm_manager:
            structured_data = self.llm_manager.extract_structured_resume_data(raw_text)
        else:
            structured_data = self._fallback_parsing(raw_text)

        return ResumeData(
            skills=structured_data.get('skills', []),
            education=structured_data.get('education', {}),
            experience=structured_data.get('experience', []),
            projects=structured_data.get('projects', []),
            certifications=structured_data.get('certifications', []),
            raw_text=raw_text,
            summary=structured_data.get('summary', '')
        )

    def _fallback_parsing(self, text: str) -> Dict:
        """Fallback parsing without LLM"""
        skills = re.findall(r'(?i)(?:skills|technical skills)[:\-\s]*(.*?)(?=\n\n|\n[A-Z]|$)', text)
        skills = [skill.strip() for skill in re.split(r'[,\-\•]', skills[0])] if skills else []

        education = {}
        edu_match = re.search(r'(?i)(?:education)[:\-\s]*(.*?)(?=\n\n|\n[A-Z]|$)', text)
        if edu_match:
            education = {"degree": "Not specified", "institution": edu_match.group(1).strip()}

        return {
            "skills": skills[:15],
            "education": education,
            "experience": [],
            "projects": [],
            "certifications": [],
            "summary": "Professional with skills in " + ", ".join(skills[:3])
        }

    @staticmethod
    def calculate_match_score(internship_desc: str, resume_text: str) -> Tuple[int, Dict[str, List[str]]]:
        """
        Calculate match score between internship and resume (0-10)
        Returns score and matched keywords from raw resume text
        """
        # Keywords to match against raw resume text
        tech_keywords = ["python", "java", "c++", "javascript", "html", "css",
                         "sql", "react", "angular", "node", "django", "flask",
                         "machine learning", "ai", "data analysis", "git", "docker",
                         "aws", "azure", "gcp", "kubernetes", "ci/cd", "rest api"]

        soft_keywords = ["teamwork", "communication", "leadership", "problem solving",
                         "time management", "adaptability", "creativity", "collaboration",
                         "critical thinking", "presentation"]

        matched = {
            "technical": [],
            "soft": [],
            "education": [],
            "experience": []
        }

        # Normalize texts for case-insensitive matching
        internship_desc_lower = internship_desc.lower()
        resume_text_lower = resume_text.lower()

        # Check technical skills
        tech_score = 0
        for keyword in tech_keywords:
            if keyword in internship_desc_lower and keyword in resume_text_lower:
                matched["technical"].append(keyword)
                tech_score += 1

        # Check soft skills
        soft_score = 0
        for keyword in soft_keywords:
            if keyword in internship_desc_lower and keyword in resume_text_lower:
                matched["soft"].append(keyword)
                soft_score += 0.5

        # Check education requirements
        edu_keywords = ["degree", "bachelor", "master", "phd", "diploma", "student", "bsc", "msc", "mtech", "btech"]
        edu_score = 0
        for keyword in edu_keywords:
            if keyword in internship_desc_lower and keyword in resume_text_lower:
                matched["education"].append(keyword)
                edu_score += 0.5

        # Check experience requirements
        exp_keywords = ["experience", "year", "project", "develop", "create", "build",
                        "implement", "design", "lead", "manage", "team"]
        exp_score = 0
        for keyword in exp_keywords:
            if keyword in internship_desc_lower and keyword in resume_text_lower:
                matched["experience"].append(keyword)
                exp_score += 0.5

        # Calculate total score (max 10)
        total_score = min(10, tech_score + soft_score + edu_score + exp_score)

        return total_score, matched

    def get_resume_summary(self, resume_data: ResumeData) -> str:
        """Get formatted resume summary"""
        summary_parts = []
        
        if resume_data.skills:
            summary_parts.append(f"Skills: {', '.join(resume_data.skills[:5])}")
        
        if resume_data.education:
            edu = resume_data.education
            summary_parts.append(f"Education: {edu.get('degree', 'Degree')} from {edu.get('institution', 'Institution')}")
        
        if resume_data.experience:
            summary_parts.append(f"Experience: {len(resume_data.experience)} positions")
        
        if resume_data.projects:
            summary_parts.append(f"Projects: {len(resume_data.projects)} projects")
        
        return " | ".join(summary_parts) if summary_parts else resume_data.summary