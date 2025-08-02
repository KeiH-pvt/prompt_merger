# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Language

You are strictly required to reply in Japanese unless the user explicitly specifies a different language for the response.

## Project Overview

This is an AI Agent Prompt Consolidation System built with Python 3.11+ and managed with uv. The web-based application compares AI Agent prompts and consolidates them when similarity is high using Claude API.

## Development Commands

### Running the Application
```bash
# 1. Copy the environment file template
cp .env.example .env

# 2. Edit .env file and add your Claude API key
# ANTHROPIC_API_KEY=your_actual_api_key_here

# 3. Install dependencies
uv sync

# 4. Run the web application
uv run python main.py

# The application will start at http://localhost:5000
```

### Package Management
This project uses uv for Python package management with pyproject.toml configuration.

```bash
# Install dependencies
uv sync

# Add a new dependency
uv add <package-name>

# Add a development dependency  
uv add --dev <package-name>

# Run the application with uv
uv run python main.py
```

## Project Structure

- `main.py` - Application entry point
- `web_app.py` - Flask web application with OOP architecture:
  - `ClaudeAPIClient` - Handles Claude API interactions
  - `PromptAnalyzer` - Prompt comparison and consolidation logic
  - Flask routes for web interface and API endpoints
- `templates/index.html` - Web user interface
- `prompt_consolidator.py` - Original tkinter version (deprecated)
- `pyproject.toml` - Python project configuration
- `README.md` - Project documentation

## Architecture Notes

The web application follows object-oriented design principles with clear separation of concerns:
- **API Layer** (`ClaudeAPIClient`): Handles external Claude API communication
- **Business Logic** (`PromptAnalyzer`): Core prompt analysis and consolidation logic  
- **Presentation Layer** (Flask routes + HTML templates): Web-based user interface
- **Web Framework** (Flask): HTTP request handling and response management

The system compares AI agent configurations (Instructions + Available Tools) and provides similarity scoring (1-10). When similarity ≥ 6, it generates consolidated prompts combining the best aspects of both inputs. The web interface provides real-time analysis with Japanese language support.

## Logging System

The application uses Python's standard `logging` library for comprehensive logging:

### Log Configuration
- **Log File**: `prompt_consolidator.log` (automatically created)
- **Console Output**: Also displayed in terminal
- **Format**: `%(asctime)s - %(name)s - %(levelname)s - %(message)s`
- **Levels**: DEBUG, INFO, WARNING, ERROR

### Log Files Location
- Main log file: `prompt_consolidator.log` in project root
- Automatic rotation and timestamping

### Key Logged Events
- Application startup and shutdown
- Claude API interactions and errors
- JSON parsing success/failures with detailed error information
- GPTs data loading issues
- Authentication and configuration warnings

### Debugging JSON Issues
When JSON parsing fails, detailed logs include:
- Original response length and preview
- Cleanup process results
- Error location (line/column numbers)
- Automatic repair attempts
- Fallback partial extraction results

## Development Guidelines

**Object-Oriented Programming**: Prioritize object-oriented design patterns when developing this application. Structure code using classes, inheritance, and encapsulation principles wherever possible to maintain clean, maintainable, and scalable code architecture.

**Logging Standards**: Use the configured logger instead of print statements. Each class should have its own logger instance for better traceability.
