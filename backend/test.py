# import sqlite3

# conn = sqlite3.connect("mentor.db")
# cursor = conn.cursor()

# cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
# print(cursor.fetchall())

# cursor.execute("SELECT * FROM sessions;")
# print(cursor.fetchall())

# from vector_memory import get_embedding

# print(len(get_embedding("robot navigation using camera")))

# from vector_memory import store_memory, retrieve_memory

# store_memory(1, "robot car with camera navigation")
# store_memory(1, "motor control using arduino")

# print(retrieve_memory(1, "how does the robot see obstacles"))


from vector_memory import store_memory, retrieve_memory, should_store_memory

session_id = 1

messages = [
    "ok",
    "yes",
    "I want to build a robot car using Raspberry Pi and camera",
    "The robot should detect obstacles using computer vision",
    "cool"
]

for msg in messages:
    if should_store_memory(msg):
        store_memory(session_id, msg)
        print("Stored:", msg)
    else:
        print("Ignored:", msg)


print("\nQuery Result:\n")

results = retrieve_memory(session_id, "how will the robot detect obstacles")

print(results)