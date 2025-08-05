# import_questions.py
import database
import logging

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print("Inizializzazione del database...")
    database.init_db()
    print("Importazione delle domande dal file CSV...")
    database.import_questions_from_csv('quiz_data.csv')
    print("Operazione completata! Il database è pronto.")