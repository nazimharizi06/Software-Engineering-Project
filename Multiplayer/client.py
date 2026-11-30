import asyncio
import json
import os
import sys


BROWSER = sys.platform == "emscripten"

if BROWSER:
    import platform
else:
    import websockets


class MultiplayerClient:
    def __init__(self):
        if BROWSER:
            location = platform.window.location
            scheme = "wss" if str(location.protocol) == "https:" else "ws"
            self.server_url = f"{scheme}://{location.hostname}:8765"
        else:
            self.server_url = os.getenv("CAMPUS_SERVER_URL", "ws://localhost:8765")

        self.websocket = None
        self.party_code = None
        self.player_id = None
        self.players = []
        self.is_host = False
        self.connected = False
        self.messages = asyncio.Queue()
        self.connect_lock = asyncio.Lock()

    async def connect(self):
        async with self.connect_lock:
            if self.connected:
                return

            if BROWSER:
                ws = platform.window.WebSocket.new(self.server_url)
                self.websocket = ws

                def received(event):
                    self.messages.put_nowait(json.loads(str(event.data)))

                def closed(event):
                    if self.websocket is ws:
                        self.disconnected()

                # Keep Python references while JavaScript owns the handlers.
                self.callbacks = (received, closed)
                ws.onmessage = received
                ws.onclose = closed
                for _ in range(200):
                    if ws.readyState != 0:
                        break
                    await asyncio.sleep(0.05)
                if ws.readyState != 1:
                    ws.close()
                    raise ConnectionError("Could not open the game server.")
            else:
                self.websocket = await websockets.connect(self.server_url)
                asyncio.create_task(self.listen(self.websocket))

            self.connected = True

    def disconnected(self):
        self.connected = False
        self.messages.put_nowait({"type": "disconnected"})

    async def listen(self, socket):
        try:
            async for raw in socket:
                self.messages.put_nowait(json.loads(raw))
        except websockets.exceptions.ConnectionClosed:
            pass
        finally:
            if self.websocket is socket:
                self.disconnected()

    async def send(self, message):
        try:
            await self.connect()
            raw = json.dumps(message)
            if BROWSER:
                self.websocket.send(raw)
            else:
                await self.websocket.send(raw)
        except Exception as error:
            self.messages.put_nowait({
                "type": "error",
                "message": f"Connection failed: {error}",
            })
            
    # Create a new multiplayer party
    async def create_party(self, name="Player"):
        await self.send({
            "type": "create_party",
            "name": name
        })

    # Join an existing party
    async def join_party(self, code, name="Player"):
        await self.send({
            "type": "join_party",
            "code": code,
            "name": name
        })

    # Leave the current party
    async def leave_party(self):
        if self.connected:
            await self.send({"type": "leave_party"})

    # Ask the server to start the game
    async def start_game(self):
        if self.connected:
            await self.send({"type": "start_game"})

    # Process messages received from the server
    def process_messages(self):
        events = []

        while not self.messages.empty():
            message = self.messages.get_nowait()
            event_type = message.get("type")

            if event_type in ("party_created", "party_joined"):
                self.party_code = message["code"]
                self.player_id = message["player_id"]

            elif event_type == "party_update":
                self.party_code = message["code"]
                self.players = message["players"]
                self.is_host = (
                    self.player_id == message["host_id"]
                )

            elif event_type == "party_left":
                self.party_code = None
                self.player_id = None
                self.players = []
                self.is_host = False

            events.append(message)

        return events
