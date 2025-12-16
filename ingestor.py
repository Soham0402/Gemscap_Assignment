import asyncio
import json
import sqlite3
import websockets
from datetime import datetime
import os

# Use an absolute path or ensure the folder is created first
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.path.join(DATA_DIR, "ticks.db")

def init_db():
    # CRITICAL: Create the directory if it doesn't exist
    if not os.path.exists(DATA_DIR):
        os.makedirs(DATA_DIR)
        print(f"Created directory: {DATA_DIR}")
        
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.execute('''CREATE TABLE IF NOT EXISTS ticks 
                        (ts TIMESTAMP, symbol TEXT, price REAL, qty REAL)''')
        conn.commit()
        conn.close()
        print("Database initialized successfully.")
    except sqlite3.OperationalError as e:
        print(f"Failed to connect to DB at {DB_PATH}. Error: {e}")

async def stream_data(symbols):
    # Binance Futures WS URL
    streams = "/".join([f"{s.lower()}@trade" for s in symbols])
    url = f"wss://fstream.binance.com/ws/{streams}"
    
    async with websockets.connect(url) as ws:
        print(f"Connected to Binance for: {symbols}")
        conn = sqlite3.connect(DB_PATH)
        while True:
            msg = await ws.recv()
            data = json.loads(msg)
            # Normalize data [cite: 12]
            tick = (
                datetime.fromtimestamp(data['T'] / 1000.0),
                data['s'],
                float(data['p']),
                float(data['q'])
            )
            conn.execute("INSERT INTO ticks VALUES (?, ?, ?, ?)", tick)
            conn.commit()

if __name__ == "__main__":
    import os
    if not os.path.exists('data'): os.makedirs('data')
    init_db()
    # Edit these symbols as needed
    asyncio.run(stream_data(["BTCUSDT", "ETHUSDT"]))