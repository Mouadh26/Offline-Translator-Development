from flask import Flask, render_template, request, send_file, jsonify
import os
import fitz  # PyMuPDF
from docx import Document
from pptx import Presentation
import argostranslate.package
import argostranslate.translate

app = Flask(__name__)

# Load translation packages (this assumes you have already installed the translation packages)
# Example: argostranslate.package.install_from_path('path/to/translate-en_fr-1_1.argosmodel')

# List installed languages
installed_languages = argostranslate.translate.get_installed_languages()

# Define the translation function
def translate_text(text, from_lang_code, to_lang_code):
    from_lang = next((lang for lang in installed_languages if lang.code == from_lang_code), None)
    to_lang = next((lang for lang in installed_languages if lang.code == to_lang_code), None)
    
    if from_lang is None or to_lang is None:
        raise ValueError(f"Translation package for {from_lang_code} to {to_lang_code} not installed.")
    
    translation = from_lang.get_translation(to_lang)
    
    if translation is None:
        raise ValueError(f"Translation from {from_lang_code} to {to_lang_code} not available.")
    
    translated_text = translation.translate(text)
    return translated_text

# Function to detect language
def detect_language(text):
    detected_lang = argostranslate.translate.detect_language(text)
    return detected_lang.code

# Function to handle file translation
def translate_file(file, file_type, from_lang_code, to_lang_code):
    text = ""
    filename, file_extension = os.path.splitext(file.filename)
    if file_type != file_extension:
        raise ValueError("File type does not match the file extension")

    if file_type == ".txt":
        text = file.read().decode('utf-8')
    elif file_type == ".pdf":
        pdf_document = fitz.open(stream=file.read(), filetype="pdf")
        for page in pdf_document:
            text += page.get_text()
    elif file_type == ".docx":
        doc = Document(file)
        text = "\n".join([paragraph.text for paragraph in doc.paragraphs])
    elif file_type == ".pptx":
        ppt = Presentation(file)
        for slide in ppt.slides:
            for shape in slide.shapes:
                if hasattr(shape, "text"):
                    text += shape.text + '\n'
    
    translated_text = translate_text(text, from_lang_code, to_lang_code)
    
    output_filename = f'translated_{filename}{file_type}'
    output_filepath = os.path.join('translated_files', output_filename)
    
    if file_type == ".txt":
        with open(output_filepath, 'w', encoding='utf-8') as f:
            f.write(translated_text)
    elif file_type == ".pdf":
        doc = fitz.open()  # Create a new PDF
        page = doc.new_page()
        page.insert_text((72, 72), translated_text)
        doc.save(output_filepath)
    elif file_type == ".docx":
        doc = Document()
        doc.add_paragraph(translated_text)
        doc.save(output_filepath)
    elif file_type == ".pptx":
        ppt = Presentation()
        slide = ppt.slides.add_slide(ppt.slide_layouts[1])
        textbox = slide.shapes.add_textbox(0, 0, ppt.slide_width, ppt.slide_height)
        textbox.text_frame.text = translated_text
        ppt.save(output_filepath)
    
    return output_filepath

@app.route('/', methods=['GET', 'POST'])
def index():
    translated_text = ""
    error = ""
    active_tab = "text"  # Default to text translation tab
    if request.method == 'POST':
        input_type = request.form.get('input_type')
        from_lang = request.form['from_lang']
        to_lang = request.form['to_lang']
        
        if input_type == 'text':
            text = request.form['text']
            try:
                if from_lang == 'auto':
                    from_lang = detect_language(text)
                translated_text = translate_text(text, from_lang, to_lang)
            except Exception as e:
                error = str(e)
            active_tab = "text"
        elif input_type == 'file':
            file = request.files['file']
            file_type = request.form['file_type']
            try:
                if from_lang == 'auto':
                    from_lang = detect_language(file.read().decode('utf-8'))
                    file.seek(0)
                output_filepath = translate_file(file, file_type, from_lang, to_lang)
                return send_file(output_filepath, as_attachment=True)
            except ValueError as e:
                error = str(e)
            active_tab = "file"

    return render_template('index.html', translated_text=translated_text, languages=installed_languages, error=error, active_tab=active_tab)

@app.route('/translate', methods=['POST'])
def translate():
    data = request.json
    text = data['text']
    from_lang = data['from_lang']
    to_lang = data['to_lang']
    try:
        if from_lang == 'auto':
            from_lang = detect_language(text)
        translated_text = translate_text(text, from_lang, to_lang)
        return jsonify({'translated_text': translated_text})
    except Exception as e:
        return jsonify({'error': str(e)}), 400

@app.route('/detect', methods=['POST'])
def detect():
    data = request.json
    text = data['text']
    try:
        detected_lang = detect_language(text)
        return jsonify({'detected_lang': detected_lang})
    except Exception as e:
        return jsonify({'error': str(e)}), 400

if __name__ == '__main__':
    if not os.path.exists('translated_files'):
        os.makedirs('translated_files')
    app.run(debug=True)
