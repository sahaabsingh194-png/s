import asyncio
import logging
from datetime import datetime, timedelta
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
import re

from config import BOT_TOKEN, ADMIN_USER_ID
from telegram_scheduler import TelegramScheduler

# Initialize scheduler
scheduler = TelegramScheduler(BOT_TOKEN)

# Admin user ID (replace with your actual Telegram user ID)
ADMIN_USER_ID = int(ADMIN_USER_ID) if ADMIN_USER_ID else None

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start command"""
    user_id = update.effective_user.id
    
    if user_id != ADMIN_USER_ID:
        await update.message.reply_text("❌ You are not authorized to use this bot.")
        return
    
    welcome_text = """
🤖 **Telegram Message Scheduler Bot**

**Available Commands:**
/schedule - Schedule a new message
/list - List all scheduled messages
/cancel <id> - Cancel a scheduled message
/help - Show this help message

**Usage:**
1. Use /schedule to schedule messages
2. Format: username message "scheduled_time"
3. Example: /schedule @john Hello there! "2024-01-01 17:00:00"
    """
    
    await update.message.reply_text(welcome_text, parse_mode='Markdown')

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /help command"""
    user_id = update.effective_user.id
    
    if user_id != ADMIN_USER_ID:
        await update.message.reply_text("❌ You are not authorized to use this bot.")
        return
    
    help_text = """
📖 **How to Schedule Messages**

**Command Format:**
/schedule username message "time"

**Parameters:**
- `username`: Telegram username (without @)
- `message`: Text message to send
- `time`: Scheduled time in format "YYYY-MM-DD HH:MM:SS"

**Examples:**
1. Immediate scheduling:
   `/schedule john Hello John! "2024-12-25 17:00:00"`

2. Relative time (tomorrow):
   `/schedule jane Meeting reminder "2024-12-26 14:30:00"`

**Other Commands:**
- `/list` - View all scheduled messages
- `/cancel <id>` - Cancel a message by ID
    """
    
    await update.message.reply_text(help_text, parse_mode='Markdown')

async def schedule_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /schedule command"""
    user_id = update.effective_user.id
    
    if user_id != ADMIN_USER_ID:
        await update.message.reply_text("❌ You are not authorized to use this bot.")
        return
    
    if not context.args:
        await update.message.reply_text("❌ Usage: /schedule username message \"scheduled_time\"")
        return
    
    # Parse command arguments
    try:
        # Join all arguments and parse
        full_text = ' '.join(context.args)
        
        # Extract username (first word without @)
        first_space = full_text.find(' ')
        if first_space == -1:
            await update.message.reply_text("❌ Invalid format. Include username, message, and time.")
            return
        
        username = full_text[:first_space].lstrip('@')
        remaining_text = full_text[first_space:].strip()
        
        # Extract time (last quoted string)
        time_match = re.search(r'"([^"]*)"', remaining_text)
        if not time_match:
            await update.message.reply_text('❌ Time must be in quotes: "YYYY-MM-DD HH:MM:SS"')
            return
        
        scheduled_time_str = time_match.group(1)
        message_text = remaining_text[:time_match.start()].strip()
        
        if not message_text:
            await update.message.reply_text("❌ Message cannot be empty")
            return
        
        # Validate and schedule
        try:
            scheduled_time = datetime.strptime(scheduled_time_str, '%Y-%m-%d %H:%M:%S')
        except ValueError:
            await update.message.reply_text('❌ Invalid time format. Use: "YYYY-MM-DD HH:MM:SS"')
            return
        
        success, result = scheduler.schedule_message(username, message_text, scheduled_time)
        
        if success:
            await update.message.reply_text(f"✅ {result}\n\n📝 Message: {message_text}\n👤 To: @{username}\n⏰ Time: {scheduled_time_str}")
        else:
            await update.message.reply_text(f"❌ {result}")
            
    except Exception as e:
        logger.error(f"Error in schedule command: {e}")
        await update.message.reply_text("❌ Error processing your request. Check the format and try again.")

async def list_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /list command"""
    user_id = update.effective_user.id
    
    if user_id != ADMIN_USER_ID:
        await update.message.reply_text("❌ You are not authorized to use this bot.")
        return
    
    messages = scheduler.get_scheduled_messages()
    
    if not messages:
        await update.message.reply_text("📭 No scheduled messages found.")
        return
    
    response = "📋 **Scheduled Messages:**\n\n"
    
    for msg in messages:
        status_emoji = {
            'scheduled': '⏰',
            'sent': '✅',
            'failed': '❌',
            'cancelled': '🚫'
        }.get(msg['status'], '❓')
        
        response += f"{status_emoji} **ID {msg['id']}**\n"
        response += f"👤 @{msg['username']}\n"
        response += f"📝 {msg['message'][:50]}{'...' if len(msg['message']) > 50 else ''}\n"
        response += f"⏰ {msg['scheduled_time']}\n"
        response += f"📊 Status: {msg['status']}\n"
        response += "─" * 30 + "\n"
    
    await update.message.reply_text(response, parse_mode='Markdown')

async def cancel_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /cancel command"""
    user_id = update.effective_user.id
    
    if user_id != ADMIN_USER_ID:
        await update.message.reply_text("❌ You are not authorized to use this bot.")
        return
    
    if not context.args:
        await update.message.reply_text("❌ Usage: /cancel <message_id>")
        return
    
    try:
        message_id = int(context.args[0])
        if scheduler.cancel_message(message_id):
            await update.message.reply_text(f"✅ Message ID {message_id} cancelled successfully.")
        else:
            await update.message.reply_text(f"❌ Message ID {message_id} not found or already sent/failed.")
    except ValueError:
        await update.message.reply_text("❌ Invalid message ID. Must be a number.")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle regular messages"""
    user_id = update.effective_user.id
    
    if user_id != ADMIN_USER_ID:
        await update.message.reply_text("❌ You are not authorized to use this bot.")
        return
    
    await update.message.reply_text("🤖 Use /help to see available commands.")

def main():
    """Start the bot"""
    # Create application
    application = Application.builder().token(BOT_TOKEN).build()
    
    # Add handlers
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("schedule", schedule_command))
    application.add_handler(CommandHandler("list", list_command))
    application.add_handler(CommandHandler("cancel", cancel_command))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    
    # Start the bot
    print("🤖 Bot is running...")
    application.run_polling()

if __name__ == '__main__':
    main()