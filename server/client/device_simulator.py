"""
DEVICE SIMULATOR CLIENT
Simulates a phone sharing location via SMS/WebSocket
"""

import asyncio
import websockets
import json
import random
from datetime import datetime
import sys
import time

class DeviceSimulator:
    def __init__(self, phone_number: str, server_url: str = "ws://localhost:8765"):
        self.phone_number = phone_number
        self.server_url = server_url
        self.websocket = None
        self.is_connected = False
        self.is_sharing = False
        
        # Your actual location (CHANGE THIS!)
        self.actual_location = {
            "latitude": -6.1781,  # Tangerang latitude
            "longitude": 106.6300,  # Tangerang longitude
            "accuracy": 15
        }
    
    async def connect(self):
        """Connect to tracking server"""
        try:
            self.websocket = await websockets.connect(self.server_url)
            
            # Register as device
            await self.websocket.send(json.dumps({
                "type": "register",
                "type": "device",
                "phone_number": self.phone_number,
                "timestamp": datetime.now().isoformat()
            }))
            
            # Wait for registration confirmation
            response = await self.websocket.recv()
            print(f"📱 Device {self.phone_number} connected to server")
            self.is_connected = True
            
            # Start listening for messages
            asyncio.create_task(self.listen_for_messages())
            
        except Exception as e:
            print(f"❌ Connection error: {e}")
    
    async def listen_for_messages(self):
        """Listen for messages from server"""
        try:
            async for message in self.websocket:
                data = json.loads(message)
                
                if data.get("type") == "tracking_notification":
                    print(f"\n⚠️  TRACKING NOTIFICATION!")
                    print(f"   Officer: {data.get('officer_id')}")
                    print(f"   Warrant: {data.get('warrant_id', 'N/A')}")
                    print(f"   Message: {data.get('message')}")
                
                elif data.get("type") == "pong":
                    pass  # Heartbeat response
                
                else:
                    print(f"📨 Received: {data}")
        
        except websockets.exceptions.ConnectionClosed:
            print("🔌 Connection to server closed")
            self.is_connected = False
    
    async def start_sharing_location(self, interval: int = 5):
        """Start sharing location periodically"""
        if not self.is_connected:
            print("❌ Not connected to server")
            return
        
        self.is_sharing = True
        print(f"📍 Started sharing location every {interval} seconds")
        
        while self.is_sharing and self.is_connected:
            # Send location update
            location = self.get_current_location()
            
            await self.websocket.send(json.dumps({
                "type": "location_update",
                "phone_number": self.phone_number,
                "location": location,
                "timestamp": datetime.now().isoformat()
            }))
            
            print(f"📤 Sent location: {location['latitude']:.4f}, {location['longitude']:.4f}")
            
            # Wait for interval
            await asyncio.sleep(interval)
    
    def get_current_location(self) -> dict:
        """Get current location with slight variation"""
        # Add small random offset for realism (max ~11 meters)
        lat = self.actual_location["latitude"] + random.uniform(-0.0001, 0.0001)
        lng = self.actual_location["longitude"] + random.uniform(-0.0001, 0.0001)
        
        return {
            "latitude": lat,
            "longitude": lng,
            "accuracy": random.randint(10, 30),  # meters
            "altitude": random.uniform(0, 100),
            "speed": random.uniform(0, 5),
            "heading": random.uniform(0, 360),
            "source": "GPS",
            "battery": random.randint(20, 100)
        }
    
    async def stop_sharing(self):
        """Stop sharing location"""
        self.is_sharing = False
    
    async def disconnect(self):
        """Disconnect from server"""
        if self.websocket:
            await self.websocket.close()
        self.is_connected = False

async def main():
    print("\n" + "="*50)
    print("📱 DEVICE SIMULATOR")
    print("="*50)
    
    # Get phone number
    phone_number = input("Enter your phone number (ex: 081213685662): ").strip()
    if not phone_number:
        phone_number = "081213685662"
    
    # Get server URL
    server_url = input("Enter server URL [default: ws://localhost:8765]: ").strip()
    if not server_url:
        server_url = "ws://localhost:8765"
    
    # Get actual location
    print("\n📍 ENTER YOUR ACTUAL LOCATION:")
    lat = input(f"Latitude [default: -6.1781 (Tangerang)]: ").strip()
    lng = input(f"Longitude [default: 106.6300 (Tangerang)]: ").strip()
    
    # Create device
    device = DeviceSimulator(phone_number, server_url)
    
    if lat:
        device.actual_location["latitude"] = float(lat)
    if lng:
        device.actual_location["longitude"] = float(lng)
    
    # Connect to server
    await device.connect()
    
    # Start sharing location
    asyncio.create_task(device.start_sharing_location(interval=5))
    
    # Keep running until Ctrl+C
    try:
        while True:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        print("\n🛑 Stopping device...")
        await device.stop_sharing()
        await device.disconnect()

if __name__ == "__main__":
    asyncio.run(main())