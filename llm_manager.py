from together import Together
from typing import Optional, List, Dict, Tuple
import json
import re
import time


class LLMManager:
    """Manages LLM interactions for generating responses and cover letters with performance optimizations"""

    def __init__(self, api_key: str = None, model_name: str = "meta-llama/Llama-3.3-70B-Instruct-Turbo-Free"):
        self.api_key = api_key
        self.model_name = model_name
        self.client = Together(api_key=self.api_key)
        self.cache = {}  # Cache for repeated operations

        if not self.api_key:
            raise ValueError("Together .ai API key not provided.")

    def generate_response(self, prompt: str, max_tokens: int = 500, use_cache: bool = True) -> str:
        """Generate response using LLM with given prompt and caching"""
        # Check cache first for speed
        cache_key = hash(prompt)
        if use_cache and cache_key in self.cache:
            return self.cache[cache_key]
        
        try:
            messages = [{"role": "user", "content": prompt}]
            res = self.client.chat.completions.create(
                model=self.model_name,
                messages=messages,
                max_tokens=max_tokens,
                temperature=0.7
            )
            response = res.choices[0].message.content.strip()
            
            # Cache the response
            if use_cache:
                self.cache[cache_key] = response
            
            return response
        except Exception as e:
            raise Exception(f"LLM generation failed: {e}")

    def generate_cover_letter(self, internship_details: str, resume_summary: str) -> str:
        """Generate cover letter for internship application with caching"""
        # Check cache first
        cache_key = f"cover_letter_{hash(internship_details + resume_summary)}"
        if cache_key in self.cache:
            return self.cache[cache_key]
        
        prompt = f"""
                Generate a short and compelling answer (in 3–4 lines) to the question "Why should we hire you?" for an Internshala internship application.
                Intership Application Details is :
                {internship_details}
                User Resume Details is :
                {resume_summary}
                The answer should be:
                    • Confident but humble
                    • Relevant to the internship role
                    • Showcase key strengths, skills, or achievements
                    • End with a positive impact or what the candidate hopes to contribute"""

        response = self.generate_response(prompt, max_tokens=300)
        self.cache[cache_key] = response
        return response

    def generate_resume_summary(self, resume_text: str) -> str:
        """Generate resume summary from resume text with caching"""
        # Check cache first
        cache_key = f"resume_summary_{hash(resume_text[:1000])}"  # Use first 1000 chars for cache key
        if cache_key in self.cache:
            return self.cache[cache_key]
        
        prompt = f"""
                Analyze the following resume text and extract a concise professional summary (100-200 words)
                focusing on:
                - Key technical skills
                - Relevant work experience
                - Education highlights
                - Notable projects/achievements

                Resume Text:
                {resume_text[:5000]}  # Limit to first 5000 chars to avoid token limits

                Return only the summary text, no additional formatting or labels.
                """
        response = self.generate_response(prompt, max_tokens=400)
        self.cache[cache_key] = response
        return response

    def answer_question(self, question: str, resume_summary: str = "") -> str:
        """Answer application question using resume context with caching"""
        # Check cache first
        cache_key = f"answer_{hash(question + resume_summary)}"
        if cache_key in self.cache:
            return self.cache[cache_key]
        
        prompt = f"""
        Answer the following question professionally and concisely for an internship application.
        Use the provided resume summary as context.
        Keep responses brief (1-2 sentences) unless more detail is specifically requested.

        Resume Summary:
        {resume_summary}

        Question: {question}

        Answer:
        """
        response = self.generate_response(prompt, max_tokens=200)
        self.cache[cache_key] = response
        return response

    def score_internship_match(self, internship_details: str, resume_summary: str, 
                              user_preferences: Dict = None) -> Tuple[float, Dict]:
        """Score internship match using AI (0-10 scale) with caching"""
        # Check cache first
        cache_key = f"score_{hash(internship_details + resume_summary + str(user_preferences))}"
        if cache_key in self.cache:
            return self.cache[cache_key]
        
        prompt = f"""
        You are an expert recruiter. Score this internship (0-10) based on how well it matches this candidate's profile:

        CANDIDATE PROFILE:
        {resume_summary}

        INTERNSHIP DETAILS:
        {internship_details}

        USER PREFERENCES:
        {user_preferences or {}}

        Score based on:
        - Skills match (0-4 points)
        - Experience relevance (0-3 points) 
        - Location/preferences (0-2 points)
        - Overall fit (0-1 point)

        Respond with ONLY the score (0-10) and brief reasoning:
        Score: X.X
        Reasoning: [brief explanation]
        """

        response = self.generate_response(prompt, max_tokens=200)
        
        # Parse score from response
        score_match = re.search(r'Score:\s*(\d+\.?\d*)', response)
        score = float(score_match.group(1)) if score_match else 5.0
        
        # Extract reasoning
        reasoning_match = re.search(r'Reasoning:\s*(.+)', response)
        reasoning = reasoning_match.group(1) if reasoning_match else "No reasoning provided"
        
        result = (score, {
            "score": score,
            "reasoning": reasoning,
            "raw_response": response
        })
        
        # Cache the result
        self.cache[cache_key] = result
        return result

    def extract_structured_resume_data(self, resume_text: str) -> Dict:
        """Extract structured data from resume using LLM with caching"""
        # Check cache first
        cache_key = f"structured_data_{hash(resume_text[:2000])}"  # Use first 2000 chars for cache key
        if cache_key in self.cache:
            return self.cache[cache_key]
        
        prompt = f"""
        Analyze this resume text and extract structured information in JSON format:

        Resume Text:
        {resume_text[:3000]}

        Please extract and return ONLY a valid JSON object with these fields:
        {{
            "skills": ["list of technical skills"],
            "education": {{"degree": "...", "institution": "...", "year": "..."}},
            "experience": [{{"title": "...", "company": "...", "duration": "...", "description": "..."}}],
            "projects": [{{"name": "...", "description": "...", "technologies": "..."}}],
            "certifications": ["list of certifications"],
            "summary": "brief 2-3 sentence professional summary"
        }}
        """

        response = self.generate_response(prompt, max_tokens=800)

        try:
            # Extract JSON from response
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                result = json.loads(json_match.group())
                self.cache[cache_key] = result
                return result
            else:
                result = self._fallback_parsing(resume_text)
                self.cache[cache_key] = result
                return result
        except json.JSONDecodeError:
            result = self._fallback_parsing(resume_text)
            self.cache[cache_key] = result
            return result

    def _fallback_parsing(self, text: str) -> Dict:
        """More robust fallback parsing"""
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

    def clear_cache(self):
        """Clear the cache to free memory"""
        self.cache.clear()

    def get_cache_stats(self) -> Dict:
        """Get cache statistics"""
        return {
            "cache_size": len(self.cache),
            "cache_keys": list(self.cache.keys())[:10]  # First 10 keys
        }