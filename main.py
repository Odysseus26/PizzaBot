realToken = "YOUR BOT_TOKEN"
import os


import asyncio
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, Bot
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
    MessageHandler,
    filters
)
from telegram.error import TelegramError, NetworkError, RetryAfter, TimedOut

# Setup logging
logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)


user_data_store = {}


TICKET_FILE = "ticket_counter.txt"

def load_ticket_counter():
    if os.path.exists(TICKET_FILE):
        with open(TICKET_FILE, "r") as f:
            return int(f.read().strip())
    return 1

def save_ticket_counter(counter):
    with open(TICKET_FILE, "w") as f:
        f.write(str(counter))


startPoint = 1
save_ticket_counter(startPoint)



# Safe wrapper to catch all exceptions
def safe_async(fn):
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE):
        try:
            await fn(update, context)
        except Exception as e:
            logging.error(f"Error in {fn.__name__}: {e}", exc_info=True)
    return wrapper

# Safe bot send_message
async def safe_send(bot, chat_id, text):
    try:
        await bot.send_message(chat_id=chat_id, text=text)
    except Exception as e:
        logging.error(f"Failed to send message: {e}")

@safe_async
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    user_id = user.id
    name = user.first_name if user else "User"
    if user and user.last_name:
        name += " " + user.last_name

    context.user_data["name"] = name
    context.user_data["user_id"] = user_id
    user_data_store[user_id] = {"cheese": [], "toppings": [], "name": name}

    keyboard = [
        [InlineKeyboardButton("🧀 Mozzarella", callback_data="cheese:mozzarella")],
        [InlineKeyboardButton("🧀 Mild Cheddar", callback_data="cheese:mild cheddar")],
        [InlineKeyboardButton("🧀 Extra Sharp Cheddar", callback_data="cheese:extra sharp cheddar")],
        [InlineKeyboardButton("✅ Done", callback_data="done_cheese")]
    ]

    await update.message.reply_text(
        f"🍕 Welcome to the Pizza Party Bot, {name}!\nMake your own Pizza! This is for only half a pizza but you can order more if you want!\nSelect your cheeses (you can choose more than one):",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )
    context.user_data["state"] = "ask_cheese"

@safe_async
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    state = context.user_data.get("state")
    if state == "ask_name":
        name = update.message.text.strip()
        user_id = update.effective_user.id
        context.user_data["name"] = name
        context.user_data["user_id"] = user_id
        user_data_store[user_id] = {"cheese": [], "toppings": [], "name": name}

        keyboard = [
            [InlineKeyboardButton("🧀 Mozzarella", callback_data="cheese:mozzarella")],
            [InlineKeyboardButton("🧀 Mild Cheddar", callback_data="cheese:mild cheddar")],
            [InlineKeyboardButton("🧀 Extra Sharp Cheddar", callback_data="cheese:extra sharp cheddar")],
            [InlineKeyboardButton("✅ Done", callback_data="done_cheese")]
        ]

        await update.message.reply_text(
            "Select your cheeses (you can choose more than one):",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        context.user_data["state"] = "ask_cheese"

@safe_async
async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = update.effective_user.id
    data = query.data

    if user_id not in user_data_store:
        await query.edit_message_text("❌ Please send /start to begin your order.")
        return

    name = user_data_store[user_id]["name"]

    if data.startswith("cheese:"):
        cheese_choice = data.split(":")[1]
        cheese_list = user_data_store[user_id]["cheese"]

        if cheese_choice in cheese_list:
            cheese_list.remove(cheese_choice)
        else:
            cheese_list.append(cheese_choice)

        cheese_buttons = [
            [InlineKeyboardButton("🧀 Mozzarella", callback_data="cheese:mozzarella")],
            [InlineKeyboardButton("🧀 Mild Cheddar", callback_data="cheese:mild cheddar")],
            [InlineKeyboardButton("🧀 Extra Sharp Cheddar", callback_data="cheese:extra sharp cheddar")],
            [InlineKeyboardButton("✅ Done", callback_data="done_cheese")]
        ]
        selected_cheeses = ", ".join(cheese_list) if cheese_list else "None"
        await query.edit_message_text(
            text=f"Selected Cheeses: {selected_cheeses}\nSelect more or press Done:",
            reply_markup=InlineKeyboardMarkup(cheese_buttons)
        )

    elif data == "done_cheese":
        cheese_list = user_data_store[user_id]["cheese"]
        selected_cheeses = ", ".join(cheese_list) if cheese_list else "No cheese selected"

        toppings = ["Mushrooms", "Green Bell Peppers", "Red Bell Peppers", "Sundried Tomatoes", "Serrano Peppers", "Laving Chili", "Olives"]
        keyboard = [[InlineKeyboardButton(t, callback_data=f"topping:{t}")] for t in toppings]
        keyboard.append([
            InlineKeyboardButton("✅ Done", callback_data="done_toppings"),
            InlineKeyboardButton("❌ Cancel Order", callback_data="cancel_order")
        ])

        await query.edit_message_text(
            text=f"Cheeses selected: {selected_cheeses}\nNow pick your toppings (click as many as you like, then press Done):",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        context.user_data["state"] = "ask_toppings"

    elif data.startswith("topping:"):
        topping_choice = data.split(":")[1]
        toppings_list = user_data_store[user_id]["toppings"]

        if topping_choice in toppings_list:
            toppings_list.remove(topping_choice)
        else:
            toppings_list.append(topping_choice)

        toppings = ["Mushrooms", "Bell Peppers", "Red Bell Peppers", "Sundried Tomatoes", "Serrano Peppers", "Laving Chili", "Olives"]
        keyboard = [[InlineKeyboardButton(t, callback_data=f"topping:{t}")] for t in toppings]
        keyboard.append([
            InlineKeyboardButton("✅ Done", callback_data="done_toppings"),
            InlineKeyboardButton("❌ Cancel Order", callback_data="cancel_order")
        ])

        selected_toppings = ", ".join(toppings_list) if toppings_list else "None"
        await query.edit_message_text(
            text=f"Selected Toppings: {selected_toppings}\nSelect more or press Done:",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    elif data == "done_toppings":
        final_order = user_data_store[user_id]
        cheese_str = ", ".join(final_order["cheese"]) if final_order["cheese"] else "No cheese"
        toppings_str = ", ".join(final_order["toppings"]) if final_order["toppings"] else "No toppings"

        keyboard = [
            [InlineKeyboardButton("✅ Confirm Order", callback_data="confirm_order")],
            [InlineKeyboardButton("❌ Cancel", callback_data="cancel_order")]
        ]
        await query.edit_message_text(
            text=f"🧾 Please confirm your order:\n\nName: {name}\nCheeses: {cheese_str}\nToppings: {toppings_str}\n\n REMEMBER this is for only half a pizza.",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    elif data == "cancel_order":
        user_data_store.pop(user_id, None)
        await query.edit_message_text("❌ Your order has been canceled. Send /start to begin again.")

    elif data == "confirm_order":
        global startPoint
        final_order = user_data_store[user_id]
        cheese_str = ", ".join(final_order["cheese"]) if final_order["cheese"] else "No cheese"
        toppings_str = ", ".join(final_order["toppings"]) if final_order["toppings"] else "No toppings"

        await query.edit_message_text(
            text=f"✅ Order confirmed!\nName: {name}\nCheeses: {cheese_str}\nToppings: {toppings_str}\nTicket: {startPoint}  \n\nREMEMBER this is for only half a pizza.\nSend /start to order again."
        )

        destination_id = "YOUR_DESTINATION_CHAT_ID"  # Replace with your destination chat ID
        message = f"📬 New Pizza Order:\nName: {name}\nCheeses: {cheese_str}\nToppings: {toppings_str}\nTicket: {startPoint}"

        bot = Bot(token=realToken)
        await safe_send(bot, destination_id, message)

        startPoint += 1
        save_ticket_counter(startPoint)



# Global error handler
async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    logging.error("Exception occurred:", exc_info=context.error)

def main():
    while True:
        try:
            app = Application.builder().token(realToken).build()

            app.add_handler(CommandHandler("start", start))
            app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
            app.add_handler(CallbackQueryHandler(button_handler))
            app.add_error_handler(error_handler)

            logging.info("Bot started.")
            app.run_polling()
        except (NetworkError, TimedOut, RetryAfter, TelegramError) as e:
            logging.warning(f"Network issue or Telegram API issue: {e}. Retrying in 10s...")
            asyncio.sleep(10)
        except Exception as e:
            logging.error(f"Fatal exception in main loop: {e}", exc_info=True)
            asyncio.sleep(10)

if __name__ == "__main__":
    main()
