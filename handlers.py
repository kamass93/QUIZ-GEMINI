# handlers.py
import logging
import random
import os
import sqlite3
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, InputFile
from telegram.ext import ContextTypes, ConversationHandler
from telegram.constants import ParseMode

import database
import utils

CHOOSE_CATEGORY, ASK_QUESTION = range(2)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    database.delete_user_state(user_id)
    
    keyboard = [
        [InlineKeyboardButton("🧠 Inizia un Nuovo Quiz", callback_data="start_quiz")],
        [InlineKeyboardButton("🏆 Classifiche", callback_data="leaderboard_menu")],
        [InlineKeyboardButton("📊 Le Mie Statistiche", callback_data="my_stats")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        "👋 *Benvenuto al Quiz Bot Pro!* 🏥\n\nCosa vuoi fare?",
        reply_markup=reply_markup,
        parse_mode=ParseMode.MARKDOWN
    )
    return ConversationHandler.END

async def my_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    stats = database.get_user_stats(query.from_user.id)
    
    text = (
        f"📊 *Le Tue Statistiche*\n\n"
        f"🔹 Quiz Giocati: *{stats['quizzes_played']}*\n"
        f"🎯 Precisione Media: *{stats['average_accuracy']:.2f}%*\n"
        f"✅ Risposte Corrette Totali: *{stats['total_correct']}*\n"
        f"❓ Domande Totali: *{stats['total_questions']}*"
    )
    
    keyboard = [[InlineKeyboardButton("⬅️ Torna al Menu", callback_data="main_menu")]]
    await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode=ParseMode.MARKDOWN)

async def leaderboard_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    categories = database.get_categories()
    keyboard = [[InlineKeyboardButton(cat.title(), callback_data=f"leaderboard_{cat}")] for cat in categories]
    keyboard.append([InlineKeyboardButton("⬅️ Torna al Menu", callback_data="main_menu")])
    
    await query.edit_message_text("🏆 *Classifiche*\n\nScegli una categoria:", reply_markup=InlineKeyboardMarkup(keyboard), parse_mode=ParseMode.MARKDOWN)

async def show_leaderboard(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    category = query.data.split('_', 1)[1]
    
    top_scores = database.get_leaderboard(category)
    
    if not top_scores:
        leaderboard_text = "Nessun punteggio registrato per questa categoria."
    else:
        leaderboard_text = f"🏆 *Top 10 - {category.title()}*\n\n"
        medals = ["🥇", "🥈", "🥉"]
        for i, (username, score, total) in enumerate(top_scores):
            medal = medals[i] if i < 3 else f"*{i+1}.*"
            leaderboard_text += f"{medal} @{username or 'N/A'}: *{score}/{total}*\n"
            
    keyboard = [[InlineKeyboardButton("⬅️ Torna alle Categorie", callback_data="leaderboard_menu")]]
    await query.edit_message_text(leaderboard_text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode=ParseMode.MARKDOWN)

async def choose_category(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    categories = database.get_categories()
    keyboard = [[InlineKeyboardButton(f"📚 {cat.title()}", callback_data=cat)] for cat in categories]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await query.edit_message_text(
        "Scegli una categoria per iniziare il quiz:",
        reply_markup=reply_markup
    )
    return CHOOSE_CATEGORY

async def start_quiz_flow(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    category = query.data

    questions = database.get_questions_by_category(category, limit=10)
    if not questions:
        await query.edit_message_text("⚠️ Nessuna domanda trovata per questa categoria.")
        return CHOOSE_CATEGORY

    question_ids = [q['id'] for q in questions]
    database.create_user_state(user_id, category, question_ids)
    
    await ask_question(update, context)
    return ASK_QUESTION

async def ask_question(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = query.from_user.id
    
    state = database.get_user_state(user_id)
    if not state:
        await query.edit_message_text("⚠️ Sessione scaduta. Riavvia con /start.")
        return ConversationHandler.END

    question_ids = state['question_ids'].split(',')
    current_index = state['current_question_index']

    if current_index >= len(question_ids):
        return await end_quiz(update, context)

    q_id = question_ids[current_index]
    question = database.get_question_by_id(q_id)
    
    options = question['options'].split(';')
    random.shuffle(options)
    
    keyboard = [[InlineKeyboardButton(opt, callback_data=f"ans_{opt}")] for opt in options]
    reply_markup = InlineKeyboardMarkup(keyboard)

    progress = "🟩" * current_index + "⬜" * (len(question_ids) - current_index)
    question_text = (
        f"🎯 Categoria: *{state['category'].title()}* | Punteggio: *{state['score']}*\n"
        f"📊 Progresso: {progress}\n\n"
        f"❓ *Domanda {current_index + 1}/{len(question_ids)}*\n\n"
        f"_{question['question']}_"
    )

    image_path = question.get("image_path")
    if image_path and os.path.exists(image_path):
        await context.bot.send_photo(chat_id=user_id, photo=open(image_path, 'rb'))
        await query.message.reply_text(question_text, reply_markup=reply_markup, parse_mode=ParseMode.MARKDOWN)
        await query.delete_message()
    else:
        await query.edit_message_text(question_text, reply_markup=reply_markup, parse_mode=ParseMode.MARKDOWN)

    return ASK_QUESTION


async def handle_answer(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    user_id = query.from_user.id
    user_answer = query.data.split('_', 1)[1]
    
    state = database.get_user_state(user_id)
    question_ids = state['question_ids'].split(',')
    q_id = question_ids[state['current_question_index']]
    question = database.get_question_by_id(q_id)
    
    correct_answer = question['answer']
    
    if user_answer.strip().lower() == correct_answer.strip().lower():
        feedback_text = "✅ *Corretto!*"
        new_score = state['score'] + 1
    else:
        feedback_text = f"❌ *Sbagliato!*\nLa risposta corretta era: *{correct_answer}*"
        new_score = state['score']
    
    new_index = state['current_question_index'] + 1
    database.update_user_state(user_id, new_index, new_score)
    
    await query.edit_message_text(f"{query.message.text}\n\n---\n{feedback_text}", parse_mode=ParseMode.MARKDOWN)
    
    await context.job_queue.run_once(lambda ctx: ask_question(update, context), 1.5)
    
    return ASK_QUESTION

async def end_quiz(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user = query.from_user
    state = database.get_user_state(user.id)
    
    total_questions = len(state['question_ids'].split(','))
    
    database.save_final_score(user.id, user.username, state['category'], state['score'], total_questions)
    
    final_text = (
        f"🏁 *Quiz Terminato!*\n\n"
        f"Hai totalizzato *{state['score']}* punti su *{total_questions}*.\n\n"
        "Cosa vuoi fare ora?"
    )
    
    keyboard = [
        [InlineKeyboardButton("🏆 Mostra Certificato", callback_data=f"certificate")],
        [InlineKeyboardButton("🔁 Rigioca", callback_data=state['category'])],
        [InlineKeyboardButton("⬅️ Menu Principale", callback_data="main_menu")]
    ]
    
    await query.edit_message_text(final_text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode=ParseMode.MARKDOWN)
    
    database.delete_user_state(user.id)
    
    return ConversationHandler.END


async def show_certificate(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    conn = sqlite3.connect(database.DATABASE_NAME)
    c = conn.cursor()
    c.execute("SELECT username, category, score, total FROM scores WHERE user_id = ? ORDER BY timestamp DESC LIMIT 1", (query.from_user.id,))
    last_score = c.fetchone()
    conn.close()

    if not last_score:
        await query.message.reply_text("Nessun punteggio recente trovato.")
        return

    username, category, score, total = last_score
    img_path = utils.generate_score_certificate(username, category, score, total, query.from_user.id)
    
    if img_path:
        await context.bot.send_photo(
            chat_id=query.from_user.id,
            photo=open(img_path, 'rb'),
            caption=f"Ecco il tuo certificato! Complimenti!"
        )
        os.remove(img_path)
    else:
        await query.message.reply_text("Errore nella creazione del certificato.")

async def back_to_main_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    database.delete_user_state(user_id)
    
    keyboard = [
        [InlineKeyboardButton("🧠 Inizia un Nuovo Quiz", callback_data="start_quiz")],
        [InlineKeyboardButton("🏆 Classifiche", callback_data="leaderboard_menu")],
        [InlineKeyboardButton("📊 Le Mie Statistiche", callback_data="my_stats")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.edit_message_text(
        "👋 *Benvenuto al Quiz Bot Pro!* 🏥\n\nCosa vuoi fare?",
        reply_markup=reply_markup,
        parse_mode=ParseMode.MARKDOWN
    )
    return ConversationHandler.END

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    database.delete_user_state(user_id)
    await update.message.reply_text("Quiz annullato. Torna al menu con /start.")
    return ConversationHandler.END