import os
from dotenv import load_dotenv
import upstox_client


class Streamer:
    def __init__(self, access_token):
        self.configuration = upstox_client.Configuration()
        self.configuration.access_token = access_token
        self.streamer = upstox_client.MarketDataStreamerV3(
        upstox_client.ApiClient(self.configuration))

    def on_open(self):
        self.streamer.subscribe(
            ["NSE_EQ|INE020B01018", "NSE_EQ|INE467B01029"], "full")

    def on_message(self, message):
        print(message)

    def start_streaming(self):
        self.streamer.on("open", self.on_open)
        self.streamer.on("message", self.on_message)
        self.streamer.connect()

    def main():
        configuration = upstox_client.Configuration()
        access_token = "eyJ0eXAiOiJKV1QiLCJrZXlfaWQiOiJza192MS4wIiwiYWxnIjoiSFMyNTYifQ.eyJzdWIiOiI1RUE5S0YiLCJqdGkiOiI2YWU4MjU5OTBiMDRiZDFkNjZhYjMxYWEiLCJpc011bHRpQ2xpZW50IjpmYWxzZSwiaXNQbHVzUGxhbiI6ZmFsc2UsImlhdCI6MTc5MzU5ODg3MywiaXNzIjoidWRhcGktZ2F0ZXdheS1zZXJ2aWNlIiwiZXhwIjoxNzkzNjU2ODAwfQ.l4eEbgCKR6reyNdLfycnqm6Iusl8Yv2T5RqxRucrico"
        configuration.access_token = access_token

        streamer = upstox_client.MarketDataStreamerV3(
            upstox_client.ApiClient(configuration))

        def on_open():
            streamer.subscribe(
                ["NSE_EQ|INE020B01018", "NSE_EQ|INE467B01029"], "full")

        def on_message(message):
            print(message)

        streamer.on("open", on_open)
        streamer.on("message", on_message)

        streamer.connect()

if __name__ == "__main__":
    main()