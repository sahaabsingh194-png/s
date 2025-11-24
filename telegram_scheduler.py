import asyncio
import logging
from datetime import datetime, timedelta
import schedule
import time
import threading
from telegram import Bot
from telegram.error import TelegramError
import json
import os

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

class TelegramScheduler:
    def __init__(self, bot_token):
        self.bot = Bot(token=bot_token)
        self.scheduled_messages_file = 'scheduled_messages.json'
        self.load_scheduled_messages()
        
    def load_scheduled_messages(self):
        """Load scheduled messages from JSON file"""
        try:
            if os.path.exists(self.scheduled_messages_file):
                with open(self.scheduled_messages_file, 'r') as f:
                    self.scheduled_messages = json.load(f)
            else:
                self.scheduled_messages = []
        except Exception as e:
            logger.error(f"Error loading scheduled messages: {e}")
            self.scheduled_messages = []
    
    def save_scheduled_messages(self):
        """Save scheduled messages to JSON file"""
        try:
            with open(self.scheduled_messages_file, 'w') as f:
                json.dump(self.scheduled_messages, f, indent=2)
        except Exception as e:
            logger.error(f"Error saving scheduled messages: {e}")
    
    async def send_message(self, username, message):
        """Send message to a user"""
        try:
            # Try to send message to username
            await self.bot.send_message(chat_id=f"@{username}", text=message)
            logger.info(f"Message sent to @{username}")
            return True
        except TelegramError as e:
            logger.error(f"Error sending message to @{username}: {e}")
            return False
    
    def schedule_message(self, username, message, scheduled_time):
        """Schedule a message for specific time"""
        try:
            # Parse scheduled time
            if isinstance(scheduled_time, str):
                scheduled_dt = datetime.strptime(scheduled_time, '%Y-%m-%d %H:%M:%S')
            else:
                scheduled_dt = scheduled_time
            
            current_time = datetime.now()
            
            if scheduled_dt <= current_time:
                return False, "Scheduled time must be in the future"
            
            # Calculate delay in seconds
            delay_seconds = (scheduled_dt - current_time).total_seconds()
            
            # Create message data
            message_data = {
                'id': len(self.scheduled_messages) + 1,
                'username': username,
                'message': message,
                'scheduled_time': scheduled_dt.strftime('%Y-%m-%d %H:%M:%S'),
                'created_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'status': 'scheduled'
            }
            
            self.scheduled_messages.append(message_data)
            self.save_scheduled_messages()
            
            # Schedule the message
            threading.Timer(delay_seconds, self.execute_scheduled_message, [message_data['id']]).start()
            
            return True, f"Message scheduled for {scheduled_dt.strftime('%Y-%m-%d %H:%M:%S')}"
            
        except Exception as e:
            logger.error(f"Error scheduling message: {e}")
            return False, f"Error: {str(e)}"
    
    def execute_scheduled_message(self, message_id):
        """Execute a scheduled message"""
        async def _execute():
            # Find the message
            message_data = None
            for msg in self.scheduled_messages:
                if msg['id'] == message_id:
                    message_data = msg
                    break
            
            if not message_data:
                logger.error(f"Message with ID {message_id} not found")
                return
            
            try:
                # Send the message
                success = await self.send_message(message_data['username'], message_data['message'])
                
                # Update status
                if success:
                    message_data['status'] = 'sent'
                    message_data['sent_at'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                else:
                    message_data['status'] = 'failed'
                
                self.save_scheduled_messages()
                logger.info(f"Message {message_id} execution completed with status: {message_data['status']}")
                
            except Exception as e:
                logger.error(f"Error executing scheduled message {message_id}: {e}")
                message_data['status'] = 'failed'
                self.save_scheduled_messages()
        
        # Run the async function
        asyncio.run(_execute())
    
    def get_scheduled_messages(self):
        """Get all scheduled messages"""
        return self.scheduled_messages
    
    def cancel_message(self, message_id):
        """Cancel a scheduled message"""
        # Note: This is a simplified version. In production, you'd need to track and cancel the Timer threads
        for msg in self.scheduled_messages:
            if msg['id'] == message_id and msg['status'] == 'scheduled':
                msg['status'] = 'cancelled'
                self.save_scheduled_messages()
                return True
        return False