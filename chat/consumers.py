"""
WebSocket consumer for the real-time public chat room.

Manages a global group `chat_public`. Tracks connected users in-memory
so the "Active Users" sidebar can be updated in real time.
"""

import json
from datetime import datetime

from channels.generic.websocket import AsyncWebsocketConsumer

# In-memory store: username → channel_name  (lives as long as the process)
connected_users: dict[str, str] = {}


class ChatConsumer(AsyncWebsocketConsumer):
    """Async WebSocket consumer for the global chat room."""

    ROOM_GROUP = "chat_public"

    # ------------------------------------------------------------------
    # Connection lifecycle
    # ------------------------------------------------------------------
    async def connect(self):
        """Accept the socket and add it to the public group."""
        await self.channel_layer.group_add(self.ROOM_GROUP, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        """Remove from group, clean up user list, notify others."""
        # Find and remove this channel's username
        username = None
        for uname, ch in list(connected_users.items()):
            if ch == self.channel_name:
                username = uname
                del connected_users[uname]
                break

        await self.channel_layer.group_discard(self.ROOM_GROUP, self.channel_name)

        if username:
            # Broadcast updated user list
            await self.channel_layer.group_send(
                self.ROOM_GROUP,
                {
                    "type": "user_list",
                    "users": list(connected_users.keys()),
                },
            )
            # Broadcast system leave message
            await self.channel_layer.group_send(
                self.ROOM_GROUP,
                {
                    "type": "chat_message",
                    "message": f"{username} left the chat",
                    "username": "SYSTEM",
                    "timestamp": datetime.now().strftime("%H:%M"),
                },
            )

    # ------------------------------------------------------------------
    # Receive from WebSocket (client → server)
    # ------------------------------------------------------------------
    async def receive(self, text_data):
        """Handle incoming messages from a client."""
        data = json.loads(text_data)
        msg_type = data.get("type", "chat_message")

        if msg_type == "join":
            username = data.get("username", "Anonymous")
            connected_users[username] = self.channel_name

            # Broadcast updated user list to everyone
            await self.channel_layer.group_send(
                self.ROOM_GROUP,
                {
                    "type": "user_list",
                    "users": list(connected_users.keys()),
                },
            )
            # Broadcast system join message
            await self.channel_layer.group_send(
                self.ROOM_GROUP,
                {
                    "type": "chat_message",
                    "message": f"{username} joined the chat",
                    "username": "SYSTEM",
                    "timestamp": datetime.now().strftime("%H:%M"),
                },
            )

        elif msg_type == "chat_message":
            username = data.get("username", "Anonymous")
            message = data.get("message", "")
            if not message.strip():
                return  # ignore blanks

            await self.channel_layer.group_send(
                self.ROOM_GROUP,
                {
                    "type": "chat_message",
                    "message": message,
                    "username": username,
                    "timestamp": datetime.now().strftime("%H:%M"),
                },
            )

    # ------------------------------------------------------------------
    # Handlers for group_send events (server → each client)
    # ------------------------------------------------------------------
    async def chat_message(self, event):
        """Forward a chat message to the WebSocket client."""
        await self.send(text_data=json.dumps({
            "type": "chat_message",
            "message": event["message"],
            "username": event["username"],
            "timestamp": event["timestamp"],
        }))

    async def user_list(self, event):
        """Forward the active-user list to the WebSocket client."""
        await self.send(text_data=json.dumps({
            "type": "user_list",
            "users": event["users"],
        }))
