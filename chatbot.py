import sqlite3  #stores your chatbot's long-term memories in memory.db
import json     #JSON is used to communicate with Ollama for memory detection
import re       #this import for the new automatic memory detection feature
from ollama import chat #cconnects your python code to the Ollama 

# SETTINGS

MODEL_NAME = "llama3.2:3b" # The Ollama model to use for the chatbot. 
DATABASE_NAME = "memory.db" #The database will contain the chatbot's long-term memories.

# DATABASE

def connect_database():
   
    return sqlite3.connect(DATABASE_NAME) #It connects Python to:memory.db

def create_memory_table(): #Create the memory table if it does not already exist.
    
    connection = connect_database()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS memories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            memory TEXT NOT NULL UNIQUE
        )
    """)

    connection.commit() #Saves the database changes permanently.
    connection.close() #close the database connection

# SAVE MEMORY

def save_memory(memory): #  Save a memory permanently into SQLite.
    

    connection = connect_database() #Connects to memory.db
    cursor = connection.cursor()

    try:

        cursor.execute(
            "INSERT INTO memories (memory) VALUES (?)",
            (memory,)
        )

        connection.commit()

    except sqlite3.IntegrityError:

        # Don't save the exact same memory twice.
        pass

    connection.close()


# GET MEMORIES

def get_memories():
    """
    Get all saved memories from SQLite.
    """

    connection = connect_database()
    cursor = connection.cursor()

    cursor.execute(
        "SELECT memory FROM memories ORDER BY id ASC"
    )

    rows = cursor.fetchall()

    connection.close()

    return [row[0] for row in rows]


# DELETE ALL MEMORIES

def delete_all_memories():
    """
    Delete every saved memory.
    """

    connection = connect_database()
    cursor = connection.cursor()

    cursor.execute("DELETE FROM memories")

    connection.commit()
    connection.close()


# AUTOMATIC MEMORY DETECTION

def detect_memory(user_message):
    """
    Detect useful information from the user's message.

    This function uses two methods:

    1. Direct detection:
       Handles clear statements such as:
       - Remember that my favorite language is Python.
       - My university is ABC University.
       - My name is Rahul.

    2. Ollama detection:
       If the message is not caught by the direct rules,
       Ollama decides whether it contains useful long-term
       information.

    This makes memory much more reliable.
    """

    text = user_message.strip()

    # METHOD 1: EXPLICIT "REMEMBER THAT"

    # Example:
    # "remember that my favorite language is Python"

    match = re.match(
        r"^\s*remember\s+that\s+(.+)$",
        text,
        re.IGNORECASE
    )

    if match:

        memory = match.group(1).strip()

        if memory:

            # Convert the sentence into a clean memory.
            return memory


    # METHOD 2: COMMON PERSONAL FACTS

    # These patterns catch simple statements automatically.

    patterns = [

        # My name is Rahul.
        r"^my\s+name\s+is\s+(.+)$",

        # My university is ABC University.
        r"^my\s+university\s+is\s+(.+)$",

        # My university name is ABC University.
        r"^my\s+university\s+name\s+is\s+(.+)$",

        # My favorite programming language is Python.
        r"^my\s+favorite\s+(.+?)\s+is\s+(.+)$",

        # I live in Delhi.
        r"^i\s+live\s+in\s+(.+)$",

        # I am learning Python.
        r"^i\s+am\s+learning\s+(.+)$",

        # I study computer science.
        r"^i\s+study\s+(.+)$",

        # I want to become an AI developer.
        r"^i\s+want\s+to\s+become\s+(.+)$",
    ]


    for pattern in patterns:

        match = re.match(
            pattern,
            text,
            re.IGNORECASE
        )

        if match:

            # We found a likely long-term fact.
            return text


    # METHOD 3: ASK OLLAMA

    prompt = f"""
You are a memory detector for a personal AI chatbot.

Read the user's message.

USER MESSAGE:
{text}

Decide whether it contains useful long-term personal
information that should be remembered.

Useful information includes:
- name
- university
- school
- job
- location
- skills
- programming languages
- hobbies
- preferences
- goals
- things the user is learning

Do NOT save:
- greetings
- normal questions
- jokes
- general knowledge
- temporary requests
- calculations

Return ONLY JSON.

If useful:

{{
    "save": true,
    "memory": "short statement of the important fact"
}}

If not useful:

{{
    "save": false,
    "memory": ""
}}

USER MESSAGE:
{text}
"""

    try:

        response = chat(
            model=MODEL_NAME,
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            format="json"
        )

        result_text = response["message"]["content"]

        result = json.loads(result_text)

        if result.get("save") is True:

            memory = result.get("memory", "").strip()

            if memory:
                return memory

    except Exception as error:

        print("Memory detector warning:", error)


    # Nothing worth saving was detected.
    return None


# ASK AI

def ask_ai(conversation, memories):
    """
    Send the conversation and long-term memories to Ollama.
    """

    if memories:

        memory_text = "\n".join(
            f"- {memory}"
            for memory in memories
        )

    else:

        memory_text = "No long-term memories stored."


    system_message = f"""
You are a helpful AI assistant.

You have access to these long-term memories about the user:

{memory_text}

Use these memories when they are relevant.

Do not invent memories.

If there is no relevant memory, simply answer normally.
"""


    response = chat(
        model=MODEL_NAME,
        messages=[
            {
                "role": "system",
                "content": system_message
            },
            *conversation
        ]
    )

    return response["message"]["content"]


# MAIN PROGRAM

def main():

    # Create database and memory table.
    create_memory_table()

    print("=" * 60)
    print("🤖 AI CHATBOT WITH AUTOMATIC MEMORY")
    print("=" * 60)

    print(f"Model: {MODEL_NAME}")

    print("\nCommands:")
    print("/memory  - Show saved memories")
    print("/forget  - Delete all memories")
    print("/exit    - Exit chatbot")

    print("\nChatbot is ready!")
    print("-" * 60)


    # Current conversation memory.
    conversation = []


    # CHAT LOOP

    while True:

        user_input = input("\nYou: ").strip()


        # EXIT

        if user_input.lower() == "/exit":

            print("\nBot: Goodbye! 👋")
            break


        # SHOW MEMORY

        if user_input.lower() == "/memory":

            memories = get_memories()

            print("\n===== SAVED MEMORIES =====")

            if not memories:

                print("No memories saved.")

            else:

                for number, memory in enumerate(
                    memories,
                    start=1
                ):

                    print(f"{number}. {memory}")

            continue


        # DELETE MEMORY

        if user_input.lower() == "/forget":

            delete_all_memories()

            print("\n🗑️ All memories deleted.")

            continue


        # IGNORE EMPTY MESSAGE

        if not user_input:

            continue


        # AUTOMATIC MEMORY DETECTION

        new_memory = detect_memory(user_input)

        if new_memory:

            save_memory(new_memory)

            print(f"\n💾 Memory saved: {new_memory}")


        # ADD USER MESSAGE TO CONVERSATION

        conversation.append(
            {
                "role": "user",
                "content": user_input
            }
        )


        # GET ALL LONG-TERM MEMORIES

        memories = get_memories()


        # ASK OLLAMA

        try:

            reply = ask_ai(
                conversation,
                memories
            )

        except Exception as error:

            print("\n❌ Ollama error:")
            print(error)

            conversation.pop()

            continue


        # DISPLAY RESPONSE

        print("\nBot:", reply)


        # SAVE RESPONSE TO CURRENT CONVERSATION

        conversation.append(
            {
                "role": "assistant",
                "content": reply
            }
        )


# START PROGRAM

if __name__ == "__main__":
    main()