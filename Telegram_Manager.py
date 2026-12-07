import asyncio
import os
from dotenv import load_dotenv
from telebot.async_telebot import AsyncTeleBot
import requests
load_dotenv()

class TelegramManager:
    def __init__(self):
        self.reciever_event = asyncio.Event()
        self.chat_id = os.getenv("Telegram_Chat_ID").strip()
        self.token = os.getenv("Telegram_Token")
        self.bot = AsyncTeleBot(self.token)


        @self.bot.message_handler(func = lambda message: message.chat.id == self.chat_id)
        async def handle_message(self, message):
            try:
                text = (message.text or '').strip()
                if text:
                    print("Received message:", text)
                    self.reciever_event = set
                    return text
    
                else:
                    print(f"Nothing Received")
            except Exception as e:
                print(f"Error handling message: {e}")

    async def send_message_and_wait_for_reply(self, chat_id, message):
        #try to send message three times in failed case
        for _ in range(3):
            self.reciver_event.clear()
            try:

                await self.bot.send_message(chat_id, message)
                await asyncio.wait_for(await self.reciever_event.wait(), timeout=30)
                return
            except  Exception as e:
                print(f"Error sending message and wait for reply: {e}")


            await asyncio.sleep(2)
        print("Message Failed to send after 3 attempts.")

    async def send_message(self, message):
        for _ in range(3):
            try :
                url = f"https://api.telegram.org/bot{self.token}/sendMessage"
                payload = {"chat_id":self.chat_id,"text":message}
                response = requests.post(url = url,json  = payload,timeout=10)
                print(response.status_code)
                if response.status_code == 200:
                    print("Message sent successfully")
                    return

            except requests.RequestException as e:
                print(f"Error sending message: {e}")
            await asyncio.sleep(2)

        print("Message Failed to send after 3 attempts. from send_message function")
