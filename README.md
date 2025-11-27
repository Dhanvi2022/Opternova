
# Opternova - AI-Powered Internship Automation System

A production-ready, modular internship automation system that combines advanced AI scoring with robust browser automation to streamline internship applications on Internshala.

# Note: If you want fast, hands-free, and fully automated processing, use Script.py — it handles everything without any manual operation.

## 🚀 Features

### Core Features
- **AI-Powered Scoring**: Uses Together.ai LLM to score internships (0-10 scale) based on resume match
- **Structured Resume Parsing**: Extracts skills, education, experience, and projects using AI
- **Multi-City/Multi-Keyword Search**: Search across multiple cities and keywords simultaneously
- **Smart Application Filtering**: Only applies to internships above minimum score threshold
- **Manual Review Mode**: Review applications before submission for safety
- **Comprehensive Logging**: Detailed CSV logs and statistics tracking

### Advanced Features
- **Enhanced Browser Automation**: Robust error handling and screenshot capabilities
- **Intelligent Form Filling**: AI-powered answers to application questions
- **Cover Letter Generation**: Personalized cover letters for each application
- **Company Exclusion Lists**: Skip specific companies automatically
- **Performance Tracking**: Real-time statistics and success rate monitoring
- **Configuration Management**: JSON-based configuration with validation

## 📋 Prerequisites

- Python 3.8+
- Chrome browser installed
- Together.ai API key
- Internshala account

## 🛠️ Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd opternova
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Install Chrome WebDriver**
   ```bash
   # Chrome WebDriver is automatically managed by Selenium
   ```

4. **Configure the system**
   - Copy `intern_genius_config.json` and update with your details
   - Set your Together.ai API key
   - Update resume path and Internshala credentials

## ⚙️ Configuration

Edit `intern_genius_config.json`:

```json
{
  "together_api_key": "your-api-key-here",
  "resume_path": "path/to/your/resume.pdf",
  "internshala_email": "your-email@example.com",
  "internshala_password": "your-password",
  "keywords": ["software-development", "web-development"],
  "cities": ["mumbai", "bangalore"],
  "application_limit": 20,
  "min_match_score": 6.0,
  "use_ai_scoring": true
}
```

### Configuration Options

| Option | Description | Default |
|--------|-------------|---------|
| `together_api_key` | Together.ai API key | Required |
| `resume_path` | Path to your resume PDF | Required |
| `internshala_email` | Internshala login email | Required |
| `internshala_password` | Internshala login password | Required |
| `keywords` | Search keywords | ["software-development"] |
| `cities` | Target cities | ["mumbai"] |
| `wfh` | Work from home only | false |
| `application_limit` | Max applications | 20 |
| `min_match_score` | Minimum AI score to apply | 6.0 |
| `use_ai_scoring` | Use AI scoring vs keyword matching | true |
| `manual_review` | Manual review before submission | true |
| `browser_timeout` | Browser timeout in seconds | 15 |
| `application_delay` | Delay between applications | 2.0 |
| `search_pages` | Pages to search per keyword/city | 3 |

## 🚀 Usage

1. **Run the application**
   ```bash
   python main.py
   ```

2. **Follow the prompts**
   - Complete CAPTCHA if required
   - Review applications in manual mode
   - Monitor progress and statistics

3. **Check results**
   - View `intern_genius_log.csv` for application history
   - Check `intern_genius_detailed.log` for detailed events
   - Review `application_statistics.json` for analytics

## 📊 Features in Detail

### AI-Powered Scoring
- Analyzes internship descriptions against your resume
- Scores on skills match, experience relevance, and preferences
- Provides reasoning for each score
- Configurable minimum score threshold

### Smart Resume Parsing
- Extracts structured data using AI
- Identifies skills, education, experience, and projects
- Generates professional summary
- Fallback parsing for reliability

### Enhanced Browser Automation
- Robust error handling and recovery
- Screenshot capabilities for debugging
- Multiple page search support
- Persistent login sessions

### Application Intelligence
- AI-generated cover letters
- Smart question answering
- Multiple form field detection
- Resume upload automation

## 📈 Monitoring and Analytics

The system provides comprehensive tracking:

- **Application Statistics**: Success rates, average scores, top companies
- **Performance Metrics**: Application times, success rates by score
- **Detailed Logging**: Every action logged with timestamps
- **Export Capabilities**: Statistics exported to JSON

## 🔧 Advanced Configuration

### AI Model Settings
```json
{
  "ai_model_name": "meta-llama/Llama-3.3-70B-Instruct-Turbo-Free",
  "use_ai_scoring": true,
  "min_match_score": 6.0
}
```

### User Preferences
```json
{
  "preferred_skills": ["python", "javascript", "react"],
  "excluded_companies": ["company1", "company2"],
  "min_stipend": 5000,
  "graduation_year": 2024,
  "cgpa": 8.5
}
```

### Logging and Debugging
```json
{
  "enable_detailed_logging": true,
  "save_screenshots": false,
  "log_file_path": "intern_genius_detailed.log"
}
```

## 🛡️ Safety Features

- **Manual Review Mode**: Review each application before submission
- **Application Limits**: Prevent excessive applications
- **Score Thresholds**: Only apply to well-matched internships
- **Error Recovery**: Graceful handling of browser errors
- **Session Persistence**: Maintain login across sessions

## 📁 File Structure

```
opternova/
├── main.py                      # Entry point
├── internship_auto_applier.py   # Main orchestrator
├── config.py                    # Configuration management
├── llm_manager.py              # AI/LLM integration
├── resume_analyzer.py          # Resume parsing and analysis
├── web_driver.py               # Browser automation
├── application_handler.py       # Application form handling
├── logger.py                   # Logging and statistics
├── intern_genius_config.json   # Configuration file
├── requirements.txt            # Dependencies
└── README.md                   # This file
```

## 🔍 Troubleshooting

### Common Issues

1. **Chrome Driver Issues**
   - Ensure Chrome is installed and up to date
   - Check if Chrome is running in background

2. **API Key Issues**
   - Verify Together.ai API key is valid
   - Check API quota and limits

3. **Login Issues**
   - Complete CAPTCHA manually if required
   - Verify Internshala credentials

4. **Resume Upload Issues**
   - Ensure resume file exists and is accessible
   - Check file format (PDF recommended)

### Debug Mode

Enable detailed logging:
```json
{
  "enable_detailed_logging": true,
  "save_screenshots": true
}
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## ⚠️ Disclaimer

This tool is for educational and personal use only. Please:
- Respect website terms of service
- Use responsibly and ethically
- Don't spam applications
- Review applications before submission
- Follow platform guidelines

## 🆘 Support

For issues and questions:
1. Check the troubleshooting section
2. Review the detailed logs
3. Open an issue with detailed information
4. Include configuration and error logs 


### About Developer
- Name: Dinesh Anjana 
- Working Place: SINE, IIT Bombay
- Programming Expert: Go Developer & Automation Specialist

