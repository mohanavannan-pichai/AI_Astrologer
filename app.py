import json
import requests
from flask import Flask, render_template, request, jsonify, make_response
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

# --- CONFIGURATION ---
OLLAMA_API_URL = "http://localhost:11434/api/generate"
#OLLAMA_MODEL = "qwen3:4b"
OLLAMA_MODEL="mistral:latest"
# --- END CONFIGURATION ---

app = Flask(__name__)

# Load hierarchical place data
try:
    with open('data.json', 'r') as f:
        PLACE_DATA = json.load(f)
except FileNotFoundError:
    PLACE_DATA = {}
    print("WARNING: data.json not found. Place selection will be empty.")


# List of languages for the dropdown
LANGUAGES = [
    "English", "Hindi (हिन्दी)", "Marathi (मराठी)", "Tamil (தமிழ்)",
    "Telugu (తెలుగు)", "Bengali (বাংলা)", "French (Français)",
    "German (Deutsch)", "Spanish (Español)"
]
ASTRO_PRACTICE=["Tamil", "Vedic", "Western", "Chinese", "Mayan", "Native American"]
def generate_ollama_prompt(name, dob, tob, pob, language, astropractice):
    """Constructs the structured prompt for the Ollama model."""
    return f"""You are an expert astrologer. Generate astrology predictions based on the following details:
Name: {name}
Date of Birth: {dob}
Time of Birth: {tob}
Place of Birth: {pob}
Language: {language}
Astrology Practice:{astropractice}
Generate the following 5 predictions precisely in a list format in the {language} language and as per {astropractice} astrological practice.
1. General predictions
2. Academic/Education specific predictions
3. Personal life predictions
4. Career prediction
5. Marriage life and Childrens predictions
Provide detailed predictions under these 5 titles, output  in same titled list format. Include any introductory remark like moon sign, etc under general prediction."""

def get_predictions_from_ollama(prompt):
    """
    Communicates with the local Ollama API to get predictions.
    NOTE: This is a placeholder for actual API call, error handling is minimal.
    """
    headers = {'Content-Type': 'application/json'}
    payload = {
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": 0.3,
            "top_k": 40
        }
    }
    
    try:
        response = requests.post(OLLAMA_API_URL, headers=headers, json=payload, timeout=300)
        response.raise_for_status() # Raises an HTTPError for bad responses (4xx or 5xx)
        
        data = response.json()
        
        # The 'response' field contains the model's text output
        predictions_text = data.get('response', 'Error: Model response not found.')
        
        # Simple parsing logic to separate the 5 sections
        sections = predictions_text.split('\n\n')
        
        parsed_predictions = {}
        
        # Define expected section titles for robustness
        titles = [
            "1. General predictions",
            "2. Academic/Education specific predictions",
            "3. Personal life predictions",
            "4. Career prediction",
            "5. Marriage life and Children predictions"
        ]

        # Simple split by bullet point prefix (1., 2., etc.)
        # This assumes the LLM adheres strictly to the prompt format
        
        parts = {}
        current_key = None
        
        for line in predictions_text.split('\n'):
            line = line.strip()
            if line.startswith('1.'):
                current_key = 'general'
                parts[current_key] = line[2:].strip()
            elif line.startswith('2.'):
                current_key = 'academic'
                parts[current_key] = line[2:].strip()
            elif line.startswith('3.'):
                current_key = 'personal'
                parts[current_key] = line[2:].strip()
            elif line.startswith('4.'):
                current_key = 'career'
                parts[current_key] = line[2:].strip()
            elif line.startswith('5.'):
                current_key = 'marriage'
                parts[current_key] = line[2:].strip()
            elif current_key and line:
                parts[current_key] += '\n' + line
        
        return {
            'general': parts.get('general', 'Could not parse general prediction.'),
            'academic': parts.get('academic', 'Could not parse academic prediction.'),
            'personal': parts.get('personal', 'Could not parse personal prediction.'),
            'career': parts.get('career', 'Could not parse career prediction.'),
            'marriage': parts.get('marriage', 'Could not parse marriage/children prediction.'),
        }

    except requests.exceptions.RequestException as e:
        error_msg = f"Ollama API Error: Could not connect or receive response. Is Ollama running and model '{OLLAMA_MODEL}' loaded? Error: {e}"
        return {'error': error_msg}
    except Exception as e:
        error_msg = f"An unexpected error occurred during prediction generation: {e}"
        return {'error': error_msg}


@app.route('/', methods=['GET', 'POST'])
def index():
    """Renders the main form."""
    countries = list(PLACE_DATA.keys())
    return render_template('index.html', countries=countries, languages=LANGUAGES, astropractices=ASTRO_PRACTICE)


@app.route('/get_states', methods=['POST'])
def get_states():
    """API endpoint to get states based on country selection."""
    country = request.json.get('country')
    states = list(PLACE_DATA.get(country, {}).keys())
    return jsonify(states)


@app.route('/get_cities', methods=['POST'])
def get_cities():
    """API endpoint to get cities based on state selection."""
    country = request.json.get('country')
    state = request.json.get('state')
    cities = PLACE_DATA.get(country, {}).get(state, [])
    return jsonify(cities)


@app.route('/generate_predictions', methods=['POST'])
def generate_predictions():
    """Handles form submission, calls LLM, and returns predictions."""
    
    # 1. Collect Input Data
    try:
        data = request.json
        name = data['name']
        dob = data['dob']
        tob = data['tob']
        city = data['city']
        state = data['state']
        country = data['country']
        language = data['language']
        astropractice=data['astropractice']
    except (KeyError, TypeError):
        return jsonify({'error': 'Invalid or missing input data.'}), 400

    if not all([name, dob, tob, city, state, country, language, astropractice]):
        return jsonify({'error': 'All fields must be filled.'}), 400

    pob = f"{city}, {state}, {country}"

    # 2. Generate Prompt and Call Ollama
    prompt = generate_ollama_prompt(name, dob, tob, pob, language, astropractice)
    predictions = get_predictions_from_ollama(prompt)

    # 3. Return Results
    if 'error' in predictions:
        return jsonify(predictions), 500
    
    # Store input data in session-like structure for PDF generation
    request.environ['AstroPredictor_Input'] = {
        'Name': name, 'Date of Birth': dob, 'Time of Birth': tob,
        'Place of Birth': pob, 'Language': language, 'Astrology Practice':astropractice
    }
    request.environ['AstroPredictor_Output'] = predictions

    return jsonify(predictions)


@app.route('/export_pdf', methods=['POST'])
def export_pdf():
    """Generates and serves a PDF document of the inputs and outputs."""
    
    # Retrieve data from the request environment (passed from generate_predictions)
    # In a real-world app, you'd use a database or user session for robustness
    input_data = request.environ.get('AstroPredictor_Input', request.json.get('input_data', {}))
    output_data = request.environ.get('AstroPredictor_Output', request.json.get('output_data', {}))

    if not input_data or not output_data or 'error' in output_data:
         return jsonify({'error': 'Prediction data not found or invalid for PDF generation.'}), 400

    # Create a buffer to hold the PDF
    from io import BytesIO
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter,
                            title=f"Astro Predictions for {input_data.get('Name', 'User')}")
    styles = getSampleStyleSheet()
    Story = []

    # Custom styles
    #styles.add(ParagraphStyle(name='Heading1', fontSize=18, leading=22, spaceAfter=12, alignment=1))
    #styles.add(ParagraphStyle(name='Heading2', fontSize=14, leading=18, spaceBefore=10, spaceAfter=6, fontName='Helvetica-Bold'))
    #styles.add(ParagraphStyle(name='Normal', fontSize=10, leading=12))

    # Title
    Story.append(Paragraph("✨ Personalized Astrology Report ✨", styles['Heading1']))
    Story.append(Spacer(1, 12))

    # --- INPUT DATA TABLE ---
    Story.append(Paragraph("--- User Input Details ---", styles['Heading2']))
    input_table_data = [[key, value] for key, value in input_data.items()]
    input_table = Table(input_table_data, colWidths=[2.5*72, 5*72])
    input_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('GRID', (0, 0), (-1, -1), 0.25, colors.black),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
    ]))
    Story.append(input_table)
    Story.append(Spacer(1, 24))

    # --- OUTPUT PREDICTIONS ---
    Story.append(Paragraph("--- Astrology Predictions ---", styles['Heading2']))
    
    prediction_titles = {
        'general': "1. General Predictions",
        'academic': "2. Academic/Education Specific Predictions",
        'personal': "3. Personal Life Predictions",
        'career': "4. Career Prediction",
        'marriage': "5. Marriage Life and Children's Predictions"
    }
    
    for key, title in prediction_titles.items():
        prediction_text = output_data.get(key, 'Prediction not available.')
        Story.append(Paragraph(title, styles['Heading2']))
        
        # Replace newlines with break tags for ReportLab
        paragraphs = [Paragraph(p.strip(), styles['Normal']) for p in prediction_text.split('\n') if p.strip()]
        Story.extend(paragraphs)
        Story.append(Spacer(1, 10))


    doc.build(Story)

    # Set up the response headers for PDF download
    response = make_response(buffer.getvalue())
    response.headers['Content-Type'] = 'application/pdf'
    response.headers['Content-Disposition'] = f'attachment; filename=Astro_Prediction_{input_data.get("Name", "Report").replace(" ", "_")}.pdf'
    
    return response

if __name__ == '__main__':
    # Create the template and data files if they don't exist
    import os
    if not os.path.exists('templates'):
        os.makedirs('templates')
    
    # We will assume index.html is created next
    
    app.run(debug=True, port=5000)