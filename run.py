from deepseek import VoiceBot
import logging


logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

if __name__ == "__main__":
    bot = VoiceBot()
    try:
        bot.start()
    except KeyboardInterrupt:
        print("\nShutting down...")
    finally:
        bot.stop()

