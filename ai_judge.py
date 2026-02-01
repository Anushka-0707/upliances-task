from google import genai
from google.genai import types
import random
import json
import os
import sys
from dotenv import load_dotenv  

load_dotenv()

API_KEY = os.getenv("GENAI_API_KEY")

try:
    client = genai.Client(api_key=API_KEY)
except Exception as e:
    print(f"Error configuring API: {e}")
    sys.exit(1)

def get_bot_move():
    """Generates a random move for the bot."""
    return random.choice(["rock", "paper", "scissors"])

def construct_prompt(user_input, bot_move, bomb_available):
    return f"""
You are an AI Judge for a game called **Rock-Paper-Scissors Plus**.

Your responsibility is to:
1. Understand the user's intent from free-text input
2. Validate whether the intent follows the game rules
3. Decide the outcome of the round strictly based on rules
4. Explain the decision clearly and concisely

You must be strict, deterministic, and rule-bound. Do NOT assume intent if it is unclear.

--------------------------------------------------
GAME STATE
--------------------------------------------------
Bot Move: {bot_move}
User Bomb Status: {"AVAILABLE (can be used once)" if bomb_available else "USED (cannot be used again)"}

--------------------------------------------------
VALID MOVES
--------------------------------------------------
- rock
- paper
- scissors
- bomb (only if Bomb Status is AVAILABLE)

--------------------------------------------------
INTENT IDENTIFICATION RULES
--------------------------------------------------
- If the user clearly mentions one valid move → identify that move
- If multiple moves are mentioned → status is UNCLEAR
- If wording is metaphorical, vague, or unrelated (e.g., "I throw fire", "I win this") → UNCLEAR
- If the move is not one of the valid moves → INVALID
- Do NOT guess or infer beyond what is explicitly stated

--------------------------------------------------
VALIDATION RULES
--------------------------------------------------
VALID:
- A single valid move is clearly identified
- "bomb" is used only if Bomb Status is AVAILABLE

INVALID:
- The user tries to use "bomb" when Bomb Status is USED
- The move is not part of the valid move list

UNCLEAR:
- Ambiguous, metaphorical, or unclear intent
- Multiple possible moves mentioned
- No clear action described

--------------------------------------------------
GAME LOGIC
--------------------------------------------------
- Rock beats Scissors
- Scissors beats Paper
- Paper beats Rock
- Bomb beats Rock, Paper, and Scissors
- Bomb vs Bomb → Draw
- Same move vs same move → Draw

--------------------------------------------------
TURN OUTCOME RULE
--------------------------------------------------
- VALID move → resolve outcome normally
- INVALID or UNCLEAR move → user wastes the turn → bot wins the round

--------------------------------------------------
OUTPUT FORMAT (CRITICAL)
--------------------------------------------------
Respond with a SINGLE, STRICTLY VALID JSON object.
NO markdown. NO extra text. NO explanations outside JSON.

JSON keys:
- intent: "rock" | "paper" | "scissors" | "bomb" | "unknown"
- status: "VALID" | "INVALID" | "UNCLEAR"
- winner: "user" | "bot" | "draw"
- reasoning: short, clear explanation tied directly to rules

--------------------------------------------------
USER INPUT
--------------------------------------------------
\"\"\"{user_input}\"\"\"
"""


def run_game():
    print("--- WELCOME TO AI JUDGE: ROCK-PAPER-SCISSORS PLUS ---")
    print("Rules: Rock, Paper, Scissors, and 'Bomb' (once per game).")
    print("Type 'exit' to quit.\n")

    bomb_available = True 
    round_num = 1

    while True:
        user_input = input(f"\n[Round {round_num}] Enter your move: ").strip()
        
        if user_input.lower() == 'exit':
            break
        if not user_input:
            continue

        # 1. Generate Bot Move
        bot_move = get_bot_move()

        # 2. Build Prompt
        prompt = construct_prompt(user_input, bot_move, bomb_available)

        try:
            # 3. Call Gemini (Using the new SDK syntax)
            response = client.models.generate_content(
                model="gemini-2.0-flash",
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json", 
                    temperature=0.1 # Low temperature for consistent logic
                )
            )
            
            # 4. Parse JSON (No need to strip markdown ```json anymore)
            decision = json.loads(response.text)

            # 5. Display Output
            print("\n--- JUDGE'S DECISION ---")
            print(f"User Input:   '{user_input}'")
            print(f"Interpreted:  {decision.get('intent', 'N/A').upper()}")
            print(f"Bot Played:   {bot_move.upper()}")
            print(f"Move Status:  {decision.get('status')}")
            print(f"Winner:       {decision.get('winner').upper()}")
            print(f"Reasoning:    {decision.get('reasoning')}")
            print("------------------------")

            # 6. Update State
            if decision.get('intent') == 'bomb' and decision.get('status') == 'VALID':
                bomb_available = False
                print(">>> NOTICE: You have used your single BOMB. You cannot use it again.")

            round_num += 1

        except Exception as e:
            print(f"Error calling AI Judge: {e}")
            print("Tip: Check your API Key and ensure you have internet access.")

if __name__ == "__main__":
    run_game()