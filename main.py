

import logging
import os
import sys
import traceback



os.makedirs("logs", exist_ok=True)
os.makedirs("memory", exist_ok=True)


# --------------------------------------------------
# Logging
# --------------------------------------------------

logging.basicConfig(
    filename="logs/assistant.log",
    level=logging.DEBUG,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger("AI_Assistant")


# --------------------------------------------------
# Debug Printing
# --------------------------------------------------

DEBUG = True


def debug(msg):
    if DEBUG:
        print(f"[DEBUG] {msg}")
    logger.debug(msg)


# --------------------------------------------------
# Global Exception Handler
# --------------------------------------------------

def handle_exception(exc_type, exc_value, exc_traceback):

    if issubclass(exc_type, KeyboardInterrupt):
        sys.__excepthook__(exc_type, exc_value, exc_traceback)
        return

    logger.error(
        "".join(
            traceback.format_exception(
                exc_type,
                exc_value,
                exc_traceback
            )
        )
    )

    print("\nAn unexpected error occurred.")
    print("See logs/assistant.log")


sys.excepthook = handle_exception


# --------------------------------------------------
# Splash
# --------------------------------------------------

def splash():

    print("=" * 45)
    print("      AI Desktop Assistant")
    print("=" * 45)
    print("Initializing...")
    print()


# --------------------------------------------------
# Main
# --------------------------------------------------

def main():

    splash()

    debug("Starting assistant...")

    # Try importing GUI
    try:

        from ui.app import AssistantGUI

        debug("GUI module imported.")

        app = AssistantGUI(debug=DEBUG)

        debug("Launching GUI...")

        app.run()

    except ModuleNotFoundError:

        print()
        print("ui/app.py not found yet.")
        print("We'll create it in Message 2.")
        print()

        logger.warning("GUI module missing.")

    except Exception as e:

        logger.exception(e)

        print("\nApplication crashed.")
        print(e)


# --------------------------------------------------

if __name__ == "__main__":
    main()