# utils.py
from PIL import Image, ImageDraw, ImageFont
from datetime import datetime
import logging

FONT_PATH = "assets/Inter-Bold.ttf"

def generate_score_certificate(username: str, category: str, score: int, total: int, user_id: int):
    try:
        img = Image.new('RGB', (800, 400), color='#3A5FCD')
        d = ImageDraw.Draw(img)

        try:
            font_large = ImageFont.truetype(FONT_PATH, 40)
            font_medium = ImageFont.truetype(FONT_PATH, 30)
        except IOError:
            logging.warning("Font non trovato, uso il font di default.")
            font_large = ImageFont.load_default()
            font_medium = ImageFont.load_default()

        d.text((50, 50), "Certificato Quiz Sanitario", fill='white', font=font_large)
        d.line([(50, 100), (750, 100)], fill='white', width=2)
        
        lines = [
            f"Utente: @{username}",
            f"Categoria: {category.title()}",
            f"Punteggio Finale: {score}/{total}",
            f"Data: {datetime.now().strftime('%d/%m/%Y')}"
        ]
        
        for i, line in enumerate(lines):
            d.text((50, 140 + i*50), line, fill='white', font=font_medium)
            
        d.text((550, 350), "Quiz Bot Pro", fill='white', font=font_medium)

        img_path = f"temp_certificate_{user_id}.png"
        img.save(img_path)
        return img_path
    except Exception as e:
        logging.error(f"Errore durante la generazione dell'immagine: {e}")
        return None