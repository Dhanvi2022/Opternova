import csv
import os
import time
import json
from typing import Dict, Any, List
from datetime import datetime


class ApplicationLogger:
    """Handles logging of application attempts and results"""

    def __init__(self, log_file: str = "intern_genius_log.csv", detailed_log: str = "intern_genius_detailed.log"):
        self.log_file = log_file
        self.detailed_log = detailed_log
        self._ensure_log_file_exists()
        self._ensure_detailed_log_exists()

    def _ensure_log_file_exists(self):
        """Create log file with headers if it doesn't exist"""
        if not os.path.exists(self.log_file):
            with open(self.log_file, "w", newline='') as csvfile:
                headers = [
                    "timestamp", "title", "company", "location", "stipend", "link", 
                    "match_score", "ai_score", "ai_reasoning", "applied", "success", 
                    "error_message", "application_time", "keywords_matched"
                ]
                writer = csv.DictWriter(csvfile, fieldnames=headers)
                writer.writeheader()

    def _ensure_detailed_log_exists(self):
        """Create detailed log file if it doesn't exist"""
        if not os.path.exists(self.detailed_log):
            with open(self.detailed_log, "w") as f:
                f.write(f"# Intern Genius Detailed Log - Started at {datetime.now()}\n")
                f.write("# Format: [TIMESTAMP] [LEVEL] [MESSAGE]\n\n")

    def log_application(self, application_data: Dict[str, Any]):
        """Log a successful application"""
        # Add timestamp if not present
        if "timestamp" not in application_data:
            application_data["timestamp"] = datetime.now().isoformat()

        with open(self.log_file, "a", newline='') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=application_data.keys())

            # Write header if file is empty
            if os.stat(self.log_file).st_size == 0:
                writer.writeheader()

            writer.writerow(application_data)

    def log_detailed_event(self, level: str, message: str, data: Dict = None):
        """Log detailed event for debugging"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] [{level.upper()}] {message}"
        
        if data:
            log_entry += f" | Data: {json.dumps(data, default=str)}"
        
        with open(self.detailed_log, "a") as f:
            f.write(log_entry + "\n")

    def get_application_count(self) -> int:
        """Get total number of applications logged"""
        try:
            with open(self.log_file, "r") as csvfile:
                reader = csv.reader(csvfile)
                return sum(1 for row in reader) - 1  # Subtract header row
        except FileNotFoundError:
            return 0

    def get_recent_applications(self, limit: int = 10) -> List[Dict]:
        """Get recent applications from log"""
        applications = []
        try:
            with open(self.log_file, "r") as csvfile:
                reader = csv.DictReader(csvfile)
                applications = list(reader)

            # Return most recent applications
            return applications[-limit:] if len(applications) > limit else applications
        except FileNotFoundError:
            return []

    def get_statistics(self) -> Dict[str, Any]:
        """Get comprehensive application statistics"""
        applications = self.get_recent_applications(1000)  # Get all applications
        
        if not applications:
            return {
                "total_applications": 0,
                "successful_applications": 0,
                "success_rate": 0.0,
                "average_match_score": 0.0,
                "average_ai_score": 0.0,
                "top_companies": [],
                "top_locations": [],
                "average_stipend": 0.0,
                "recent_applications": []  
            }

        # Calculate statistics
        total = len(applications)
        successful = len([app for app in applications if app.get('success', 'false').lower() == 'true'])
        success_rate = (successful / total) * 100 if total > 0 else 0

        # Score statistics
        match_scores = [float(app.get('match_score', 0)) for app in applications if app.get('match_score')]
        ai_scores = [float(app.get('ai_score', 0)) for app in applications if app.get('ai_score')]
        
        avg_match_score = sum(match_scores) / len(match_scores) if match_scores else 0
        avg_ai_score = sum(ai_scores) / len(ai_scores) if ai_scores else 0

        # Company statistics
        companies = [app.get('company', 'Unknown') for app in applications]
        company_counts = {}
        for company in companies:
            company_counts[company] = company_counts.get(company, 0) + 1
        top_companies = sorted(company_counts.items(), key=lambda x: x[1], reverse=True)[:5]

        # Location statistics
        locations = [app.get('location', 'Unknown') for app in applications]
        location_counts = {}
        for location in locations:
            location_counts[location] = location_counts.get(location, 0) + 1
        top_locations = sorted(location_counts.items(), key=lambda x: x[1], reverse=True)[:5]

        # Stipend statistics
        stipends = []
        for app in applications:
            stipend_text = app.get('stipend', '0')
            try:
                # Extract numeric value from stipend text
                import re
                numbers = re.findall(r'\d+', stipend_text)
                if numbers:
                    stipends.append(int(numbers[0]))
            except:
                pass
        avg_stipend = sum(stipends) / len(stipends) if stipends else 0

        return {
            "total_applications": total,
            "successful_applications": successful,
            "success_rate": round(success_rate, 2),
            "average_match_score": round(avg_match_score, 2),
            "average_ai_score": round(avg_ai_score, 2),
            "top_companies": top_companies,
            "top_locations": top_locations,
            "average_stipend": round(avg_stipend, 2),
            "recent_applications": applications[-5:]  # Last 5 applications
        }

    def print_statistics(self):
        """Print application statistics"""
        stats = self.get_statistics()
        
        print(f"\n📊 Application Statistics:")
        print(f"   Total Applications: {stats['total_applications']}")
        print(f"   Successful Applications: {stats['successful_applications']}")
        print(f"   Success Rate: {stats['success_rate']}%")
        print(f"   Average Match Score: {stats['average_match_score']}/10")
        print(f"   Average AI Score: {stats['average_ai_score']}/10")
        print(f"   Average Stipend: ₹{stats['average_stipend']}")

        if stats['top_companies']:
            print(f"\n🏢 Top Companies Applied:")
            for company, count in stats['top_companies']:
                print(f"   - {company}: {count} applications")

        if stats['top_locations']:
            print(f"\n🌍 Top Locations:")
            for location, count in stats['top_locations']:
                print(f"   - {location}: {count} applications")

        if stats['recent_applications']:
            print(f"\n📋 Recent Applications:")
            for app in stats['recent_applications']:
                print(f"   - {app.get('title', 'N/A')} at {app.get('company', 'N/A')} "
              f"(Score: {app.get('ai_score', app.get('match_score', 'N/A'))})")
        print(f"\n📁 Log files:")
        print(f"   - CSV Log: {self.log_file}")
        print(f"   - Detailed Log: {self.detailed_log}")

    def export_statistics(self, output_file: str = "application_statistics.json"):
        """Export statistics to JSON file"""
        stats = self.get_statistics()
        with open(output_file, 'w') as f:
            json.dump(stats, f, indent=2, default=str)
        print(f"📊 Statistics exported to: {output_file}")

    def get_ai_score_analysis(self) -> Dict[str, Any]:
        """Analyze AI scoring performance"""
        applications = self.get_recent_applications(1000)
        
        ai_scores = []
        success_by_score = {}
        
        for app in applications:
            ai_score = app.get('ai_score')
            if ai_score:
                score = float(ai_score)
                ai_scores.append(score)
                
                # Group by score range
                score_range = f"{int(score)}-{int(score)+1}"
                if score_range not in success_by_score:
                    success_by_score[score_range] = {"total": 0, "successful": 0}
                
                success_by_score[score_range]["total"] += 1
                if app.get('success', 'false').lower() == 'true':
                    success_by_score[score_range]["successful"] += 1

        return {
            "total_ai_scored": len(ai_scores),
            "average_ai_score": sum(ai_scores) / len(ai_scores) if ai_scores else 0,
            "score_distribution": success_by_score,
            "recommended_min_score": 7.0 if ai_scores else 5.0
        }