from Telegram_Manager import TelegramManager
from Technical_Indicators import Premarket_TechnicalIndicators
from Fetch_Historical_Data import Fetch_Historical_Data
#from Technical_Indicators import Show_Technical_Anlaysis
from setup import Setup,AppConfig

import os
# async def main():
#     msg_bot = TelegramManager()
#     await(msg_bot.send_message("Hello, this is a test message from the Telegram bot.")



if __name__ == "__main__":
    config = AppConfig()
    setup_obj = Setup(config)
    setup_obj.start()
    pre_market_analzer = Premarket_TechnicalIndicators(config)
    pre_market_analzer.start_technical_indicators_analysis()
    pre_market_analzer.display_df()
    #Report_obj = Show_Technical_Anlaysis(pre_market_analzer.mdf)
    #Report_obj.show_ema()
