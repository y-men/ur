import os

from dotenv import load_dotenv
from pyfiglet import Figlet

# Load environment variables from .env file
load_dotenv()

# Version
__version__ = "0.1"

def load_ascii_art(filename):
    """Load ASCII art from resources folder"""
    try:
        with open(f"resources/{filename}", "r", encoding="utf-8") as file:
            return file.read()
    except FileNotFoundError:
        return "ASCII art file not found"

if __name__ == "__main__":
    figlet = Figlet(font="small")
    ascii_art = load_ascii_art("ultra_minimal.txt")
    figlet_text = figlet.renderText("under.radar")
    lines = figlet_text.rstrip().split('\n')
    if lines:
        lines[-1] += f" v{__version__}"

    # Split into lines
    ascii_lines = ascii_art.rstrip('\n').split('\n')
    figlet_lines = lines
    len_ascii = len(ascii_lines)
    len_figlet = len(figlet_lines)
    max_lines = max(len_ascii, len_figlet)

    # Pad the TOP of the shorter block so the bottoms align
    if len_ascii < max_lines:
        ascii_lines = [''] * (max_lines - len_ascii) + ascii_lines
    if len_figlet < max_lines:
        figlet_lines = [''] * (max_lines - len_figlet) + figlet_lines

    # Print side by side
    for left, right in zip(ascii_lines, figlet_lines):
        print(f"{left:<15} \033[96m{right}\033[0m")
    print()
