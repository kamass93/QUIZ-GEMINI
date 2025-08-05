# main.py
import logging
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    CallbackQueryHandler,
    ConversationHandler,
)

import config
import database
import handlers

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

def main():
    database.init_db()

    app = ApplicationBuilder().token(config.TOKEN).build()

    quiz_conv_handler = ConversationHandler(
        entry_points=[CallbackQueryHandler(handlers.choose_category, pattern='^start_quiz$')],
        states={
            handlers.CHOOSE_CATEGORY: [CallbackQueryHandler(handlers.start_quiz_flow)],
            handlers.ASK_QUESTION: [
                CallbackQueryHandler(handlers.handle_answer, pattern='^ans_')
            ],
        },
        fallbacks=[CommandHandler("cancel", handlers.cancel)],
        map_to_parent={
            ConversationHandler.END: ConversationHandler.END,
        }
    )
    
    app.add_handler(CommandHandler("start", handlers.start))
    app.add_handler(CallbackQueryHandler(handlers.back_to_main_menu, pattern='^main_menu$'))
    app.add_handler(CallbackQueryHandler(handlers.my_stats, pattern='^my_stats$'))
    app.add_handler(CallbackQueryHandler(handlers.leaderboard_menu, pattern='^leaderboard_menu$'))
    app.add_handler(CallbackQueryHandler(handlers.show_leaderboard, pattern='^leaderboard_'))
    app.add_handler(CallbackQueryHandler(handlers.show_certificate, pattern='^certificate$'))

    app.add_handler(quiz_conv_handler)

    logging.info("Bot avviato...")
    app.run_polling()

if __name__ == "__main__":
    main()