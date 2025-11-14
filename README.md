📝 README: Application Setup and Run Guide


Astro Prediction Generator with Ollama

This application is a Python Flask web interface for generating astrology predictions by using a locally hosted LLM via Ollama.

A. Prerequisites

You must have the following installed and configured:
1. Python 3.x
2. Ollama: Installed and running on your system (defaulting to http://localhost:11434).
3. Model: The gpt-oss:20b or any other model must be pulled and available locally.


C. Project Setup

Follow these steps to set up the environment:
1. Create Project Folder: Create a directory (e.g., astro_app).
2. Create Files: Place the files provided (app.py, requirements.txt, data.json) and the templates/index.html file into the correct structure.
3. Create Virtual Environment (Recommended):Bashpython -m venv venv
4. source venv/bin/activate  # On Windows: venv\Scripts\activate
5. 
6. Install Dependencies: Install the necessary Python libraries.Bashpip install -r requirements.txt


D. Application Structure

Your project directory should look like this:
astro_app/
├── app.py              # Main Flask application logic
├── data.json           # Mock hierarchical place data
├── requirements.txt    # Python dependencies
└── templates/
    └── index.html      # Frontend HTML with JavaScript for dynamic forms

E. How to Run the Application

1. Ensure Ollama is Running: Start your Ollama server in the background if it's not already running automatically.
2. Run the Flask App: Execute the main Python file.Bashpython app.py
3. Access the App: Open your web browser and navigate to:http://127.0.0.1:5000/ or http://localhost:5000/

F. Functionality

Button	Action
Generate Astro Predictions::Gathers all form data, constructs the prompt, sends it to the local Ollama API, parses the 5 predictions, and displays them in the text areas.
Export to PDF::(Enabled after generation) Bundles the user input details and the 5 generated predictions into a well-organized PDF document for download using ReportLab.
Clear All::Resets all input fields and clears the prediction output text areas.
