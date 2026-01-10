"""
POLICE TRACKING WEBSOCKET SERVER
Deploy to Render: wss://your-app.onrender.com
"""

import asyncio
import websockets
import json
import uuid
import os
from datetime import datetime
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class PoliceTrackingServer:
    def __init__(self):
        self.devices = {}      # phone -> websocket
        self.police = {}       # officer_id -> websocket
        self.locations = {}    # phone -> location data
        self.tracking = {}     # officer_id -> [phone_numbers]
        logger.info("🚀 Police Tracking Server started")
    
    async def register_device(self, websocket, phone_number):
        self.devices[phone_number] = websocket
        logger.info(f"📱 Device registered: {phone_number}")
        return {"status": "registered", "type": "device", "phone_number": phone_number}
    
    async def register_police(self, websocket, officer_id):
        self.police[officer_id] = websocket
        self.tracking[officer_id] = []
        logger.info(f"👮 Officer registered: {officer_id}")
        return {"status": "registered", "type": "police", "officer_id": officer_id}
    
    async def handle_location(self, phone_number, location):
        # Save location
        self.locations[phone_number] = {
            **location,
            "timestamp": datetime.now().isoformat(),
            "phone_number": phone_number
        }
        
        logger.info(f"📍 Location update: {phone_number}")
        
        # Send to all police tracking this device
        for officer_id, officer_ws in self.police.items():
            if phone_number in self.tracking.get(officer_id, []):
                try:
                    await officer_ws.send(json.dumps({
                        "type": "location_update",
                        "phone_number": phone_number,
                        "location": self.locations[phone_number],
                        "timestamp": datetime.now().isoformat()
                    }))
                except:
                    pass
    
    async def start_tracking(self, officer_id, phone_number, warrant_id=None):
        if officer_id not in self.tracking:
            self.tracking[officer_id] = []
        
        if phone_number not in self.tracking[officer_id]:
            self.tracking[officer_id].append(phone_number)
            logger.info(f"🔍 Officer {officer_id} tracking {phone_number}")
            
            # Notify device if connected
            if phone_number in self.devices:
                try:
                    await self.devices[phone_number].send(json.dumps({
                        "type": "tracking_notification",
                        "officer_id": officer_id,
                        "warrant_id": warrant_id,
                        "message": "Your location is being tracked",
                        "timestamp": datetime.now().isoformat()
                    }))
                except:
                    pass
            
            return {
                "status": "tracking_started",
                "phone_number": phone_number,
                "message": f"Now tracking {phone_number}"
            }
        
        return {"status": "already_tracking", "phone_number": phone_number}
    
    async def handle_client(self, websocket, path):
        client_id = str(uuid.uuid4())
        logger.info(f"🌐 New connection: {client_id}")
        
        try:
            async for message in websocket:
                try:
                    data = json.loads(message)
                    msg_type = data.get("type")
                    
                    # REGISTRATION
                    if msg_type == "register":
                        conn_type = data.get("connection_type")
                        
                        if conn_type == "device":
                            phone = data.get("phone_number")
                            if phone:
                                response = await self.register_device(websocket, phone)
                                await websocket.send(json.dumps(response))
                        
                        elif conn_type == "police":
                            officer_id = data.get("officer_id")
                            if officer_id:
                                response = await self.register_police(websocket, officer_id)
                                await websocket.send(json.dumps(response))
                    
                    # LOCATION UPDATE FROM DEVICE
                    elif msg_type == "location_update":
                        phone = data.get("phone_number")
                        location = data.get("location")
                        if phone and location:
                            await self.handle_location(phone, location)
                            await websocket.send(json.dumps({
                                "type": "acknowledge",
                                "message": "Location received",
                                "timestamp": datetime.now().isoformat()
                            }))
                    
                    # POLICE REQUEST TO TRACK
                    elif msg_type == "tracking_request":
                        officer_id = data.get("officer_id")
                        phone = data.get("phone_number")
                        warrant_id = data.get("warrant_id")
                        
                        if officer_id and phone:
                            response = await self.start_tracking(officer_id, phone, warrant_id)
                            await websocket.send(json.dumps(response))
                    
                    # HEARTBEAT
                    elif msg_type == "ping":
                        await websocket.send(json.dumps({"type": "pong"}))
                    
                    # GET CURRENT LOCATION
                    elif msg_type == "get_location":
                        phone = data.get("phone_number")
                        if phone in self.locations:
                            await websocket.send(json.dumps({
                                "type": "current_location",
                                "phone_number": phone,
                                "location": self.locations[phone]
                            }))
                        else:
                            await websocket.send(json.dumps({
                                "type": "error",
                                "message": f"No location for {phone}"
                            }))
                
                except json.JSONDecodeError:
                    await websocket.send(json.dumps({
                        "type": "error", 
                        "message": "Invalid JSON"
                    }))
        
        except websockets.exceptions.ConnectionClosed:
            logger.info(f"🔌 Connection closed: {client_id}")
            
            # Clean up disconnected clients
            for phone, ws in list(self.devices.items()):
                if ws == websocket:
                    del self.devices[phone]
                    logger.info(f"📱 Device disconnected: {phone}")
            
            for officer_id, ws in list(self.police.items()):
                if ws == websocket:
                    del self.police[officer_id]
                    if officer_id in self.tracking:
                        del self.tracking[officer_id]
                    logger.info(f"👮 Officer disconnected: {officer_id}")

# Create server instance
server = PoliceTrackingServer()

async def main():
    # Get port from Render environment
    port = int(os.environ.get("PORT", 8765))
    
    # Start WebSocket server
    async with websockets.serve(server.handle_client, "0.0.0.0", port):
        logger.info(f"🚀 Server running on ws://0.0.0.0:{port}")
        logger.info("📱 Device connect: {\"type\": \"register\", \"connection_type\": \"device\", \"phone_number\": \"+6281234567890\"}")
        logger.info("👮 Police connect: {\"type\": \"register\", \"connection_type\": \"police\", \"officer_id\": \"POL-001\"}")
        logger.info("📍 Send location: {\"type\": \"location_update\", \"phone_number\": \"+6281234567890\", \"location\": {...}}")
        logger.info("🔍 Track device: {\"type\": \"tracking_request\", \"officer_id\": \"POL-001\", \"phone_number\": \"+6281234567890\"}")
        
        # Keep server running forever
        await asyncio.Future()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8765))
    print(f"🚀 Starting Police Tracking Server on port {port}")
    asyncio.run(main())