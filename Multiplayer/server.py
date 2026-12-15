
import asyncio
import os
import json
import secrets
import string

from websockets.asyncio.server import serve

from match import Match
from player_colors import PLAYER_COLORS

# Store parties by their unique six-character codes
parties = {}
MAX_PLAYERS = 6


# Generate a unique party code
def generate_party_code():
    characters = string.ascii_uppercase + string.digits

    while True:
        code = "".join(secrets.choice(characters) for _ in range(6))
        if code not in parties:
            return code


# Send a JSON message to one player
async def send_message(websocket, message):
    await websocket.send(json.dumps(message))


# Find the party containing a particular player
def find_party(websocket):
    for code, party in parties.items():
        if websocket in party["players"]:
            return code, party

    return None, None


# Send the latest roster and host information to everyone
async def broadcast_party(code):
    party = parties.get(code)
    if party is None:
        return

    players = [
        player["name"]
        for player in party["players"].values()
    ]

    message = {
        "type": "party_update",
        "code": code,
        "players": players,
        "host_id": id(party["host"])
    }

    for websocket in list(party["players"]):
        try:
            await send_message(websocket, message)
        except Exception:
            pass

async def broadcast_colors(party):
    sockets = list(party["players"])
    roster = [
        {
            "name": party["players"][socket]["name"],
            "color": party["colors"].get(socket),
        }
        for socket in sockets
    ]
    
    await asyncio.gather(
        *(
            send_message(socket, {
                "type": "color_state",
                "you": seat,
                "players": roster,
            })
            for seat, socket in enumerate(sockets)
        ),
        return_exceptions=True,
    )
    
async def broadcast_match(party):
    frames = []

    for socket, seat in party["seats"].items():
        state = party["match"].snapshot(seat)

        # Maintain the original player colors throughout the match
        state["colors"] = party["seat_colors"]

        frames.append((socket, json.dumps(state)))

    await asyncio.gather(
        *(socket.send(frame) for socket, frame in frames),
        return_exceptions=True,
    )
    
async def remove_player(websocket):
    code, party = find_party(websocket)

    if party is None:
        return

    # Remove player from the party
    del party["players"][websocket]

    # Release their selected color
    party["colors"].pop(websocket, None)

    # Delete empty parties
    if not party["players"]:
        del parties[code]
        print(f"Party {code} closed")
        return

    # Assign a new host if the original host leaves
    if party["host"] == websocket:
        party["host"] = next(iter(party["players"]))

    phase = party["phase"]

    # Remove the player from the active match
    if phase == "playing":
        seat = party["seats"].pop(websocket)
        party["match"].leave_seat(seat)

    # Update everyone's party information
    await broadcast_party(code)

    # Refresh the appropriate screen
    if phase == "colors" and party["phase"] == "colors":
        await broadcast_colors(party)

    elif phase == "playing" and party["phase"] == "playing":
        await broadcast_match(party)

# async def broadcast_match(party):
#     # Freeze each message before yielding to another client's socket handler.
#     frames = [
#         (socket, json.dumps(party["match"].snapshot(seat)))
#         for socket, seat in party["seats"].items()
#     ]
#     await asyncio.gather(
#         *(socket.send(frame) for socket, frame in frames),
#         return_exceptions=True,
#     )

# # Remove a player and update the remaining members
# async def remove_player(websocket):
#     code, party = find_party(websocket)

#     if party is None:
#         return

#     del party["players"][websocket]
    
#     if party["started"]:
#         party["started"] = False
#         party.pop("match", None)
#         party.pop("seats", None)
#         remaining = list(party["players"])
#         await asyncio.gather(
#             *(
#                 send_message(socket, {
#                     "type": "match_ended",
#                     "message": "A player left. The host can start a new match.",
#                 })
#                 for socket in remaining
#             ),
#             return_exceptions=True,
#         )

#     # Delete the party when everyone leaves
#     if not party["players"]:
#         del parties[code]
#         print(f"Party {code} closed")
#         return

#     # Assign a new host if the previous host leaves
#     if party["host"] == websocket:
#         party["host"] = next(iter(party["players"]))

#     await broadcast_party(code)

# Handle messages from a connected player
async def handle_player(websocket):
    print("Player connected")

    try:
        async for raw_message in websocket:
            try:
                message = json.loads(raw_message)
                if not isinstance(message, dict):
                    raise ValueError()
            except (json.JSONDecodeError, ValueError):
                await send_message(websocket, {
                    "type": "error",
                    "message": "Invalid message"
                })
                continue

            action = message.get("type")

            if action == "create_party":
                await remove_player(websocket)

                name = str(message.get("name", "Host")).strip()[:20]
                name = name or "Host"
                code = generate_party_code()

                parties[code] = {
                    "players": {websocket: {"name": name}},
                    "host": websocket,
                    "phase": "lobby",
                    "colors": {},    
                }

                await send_message(websocket, {
                    "type": "party_created",
                    "code": code,
                    "player_id": id(websocket)
                })

                await broadcast_party(code)
                print(f"Party created: {code}")

            elif action == "join_party":
                code = str(message.get("code", "")).strip().upper()
                name = str(message.get("name", "Player")).strip()[:20]
                name = name or "Player"

                party = parties.get(code)

                if party is None:
                    await send_message(websocket, {
                        "type": "error",
                        "message": "Party not found"
                    })
                    continue
                

                # if party["started"]:
                #     await send_message(websocket, {
                #         "type": "error",
                #         "message": "Game already started"
                #     })
                #     continue

                
                if party["phase"] != "lobby":
                    await send_message(websocket, {
                        "type": "error",
                        "message": "Game already started"
                    })
                    continue

                if websocket not in party["players"] and len(party["players"]) >= MAX_PLAYERS:
                    await send_message(websocket, {
                        "type": "error",
                        "message": "Party is full"
                    })
                    continue

                # Leave the previous party, if any
                await remove_player(websocket)

                # Check that the target party still exists
                party = parties.get(code)
                if party is None:
                    await send_message(websocket, {
                        "type": "error",
                        "message": "Party no longer exists"
                    })
                    continue

                party["players"][websocket] = {"name": name}

                await send_message(websocket, {
                    "type": "party_joined",
                    "code": code,
                    "player_id": id(websocket)
                })

                await broadcast_party(code)
                print(f"{name} joined {code}")

            elif action == "leave_party":
                await remove_player(websocket)
                await send_message(websocket, {
                    "type": "party_left"
                })

            elif action == "start_game":
                _, party = find_party(websocket)

                if party is None or party["host"] != websocket:
                    await send_message(websocket, {
                        "type": "error",
                        "message": "Only the host can start the game.",
                    })
                    continue

                if party["phase"] == "lobby":
                    party["colors"].clear()
                    party["phase"] = "colors"
                    await broadcast_colors(party)
                    continue

                if party["phase"] != "colors":
                    continue

                sockets = list(party["players"])
                if any(socket not in party["colors"] for socket in sockets):
                    await send_message(websocket, {
                        "type": "error",
                        "message": "Every player must choose a color first.",
                    })
                    continue

                names = [party["players"][s]["name"] for s in sockets]
                party["match"] = Match(names)
                party["seats"] = {
                    socket: seat for seat, socket in enumerate(sockets)
                }
                party["seat_colors"] = [party["colors"][s] for s in sockets]
                party["phase"] = "playing"
                await broadcast_match(party)
                
            elif action == "choose_color":
                _, party = find_party(websocket)

                if party is None or party["phase"] != "colors":
                    continue

                color = message.get("color")

                # Make sure the requested color exists
                if not isinstance(color, str) or color not in PLAYER_COLORS:
                    await send_message(websocket, {
                        "type": "error",
                        "message": "Invalid color selection."
                    })
                    continue

                # Prevent players from selecting multiple colors
                if websocket in party["colors"]:
                    continue

                # First come, first served
                if color in party["colors"].values():
                    await send_message(websocket, {
                        "type": "error",
                        "message": f"{color} is already taken."
                    })
                    continue

                # Save the player's selection
                party["colors"][websocket] = color

                # Update everyone's color selection screen
                await broadcast_colors(party)
            
            # elif action == "start_game":
            #     code, party = find_party(websocket)
            #     if party is None or party["host"] != websocket:
            #         await send_message(websocket, {
            #             "type": "error",
            #             "message": "Only the party host can start.",
            #         })
            #         continue

            #     if party["started"]:
            #         continue

            #     sockets = list(party["players"])
            #     names = [party["players"][s]["name"] for s in sockets]
            #     party["match"] = Match(names)
            #     party["seats"] = {s: i for i, s in enumerate(sockets)}
            #     party["started"] = True
            #     await broadcast_match(party)

            elif action in ("move", "encounter_action","play_card"):
                _, party = find_party(websocket)
                if party is None or party["phase"] != "playing":
                    await send_message(websocket, {
                        "type": "error",
                        "message": "Start a match first.",
                    })
                    continue

                try:
                    party["match"].apply(party["seats"][websocket], message)
                except ValueError as error:
                    await send_message(websocket, {
                        "type": "error",
                        "message": str(error),
                    })
                    continue

                await broadcast_match(party)

            else:
                await send_message(websocket, {
                    "type": "error",
                    "message": "Unknown action"
                })

    finally:
        await remove_player(websocket)
        print("Player disconnected")


# Run the server until stopped
async def main():
    port = int(os.getenv("PORT", "8765"))
    async with serve(handle_player, "0.0.0.0", port):
        print("Campus Capers server running")
        print(f"WebSocket server listening on port {port}")
        await asyncio.Future()


if __name__ == "__main__":
    asyncio.run(main())
