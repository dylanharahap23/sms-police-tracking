"""
POLICE TRACKING CLIENT
For police officers to track devices in real-time
"""

import asyncio
import websockets
import json
from datetime import datetime
import sys

class PoliceTrackingClient:
    def __init__(self, officer_id: str, server_url: str = "ws://localhost:8765"):
        self.officer_id = officer_id
        self.server_url = server_url
        self.websocket = None
        self.is_connected = False
        self.tracking_devices = []
        self.location_history = {}
    
    async def connect(self):
        """Connect to tracking server"""
        try:
            self.websocket = await websockets.connect(self.server_url)
            
            # Register as police officer
            await self.websocket.send(json.dumps({
                "type": "register",
                "type": "police",
                "officer_id": self.officer_id,
                "timestamp": datetime.now().isoformat()
            }))
            
            # Wait for registration confirmation
            response = await self.websocket.recv()
            print(f"👮 Officer {self.officer_id} connected to server")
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
                
                if data.get("type") == "location_update":
                    phone_number = data.get("phone_number")
                    location = data.get("location")
                    
                    # Store in history
                    if phone_number not in self.location_history:
                        self.location_history[phone_number] = []
                    
                    self.location_history[phone_number].append({
                        "location": location,
                        "timestamp": data.get("timestamp")
                    })
                    
                    # Display update
                    self.display_location_update(phone_number, location)
                
                elif data.get("type") == "current_location":
                    phone_number = data.get("phone_number")
                    location = data.get("location")
                    print(f"\n📍 CURRENT LOCATION of {phone_number}:")
                    print(f"   {location}")
                
                elif data.get("type") == "tracking_started":
                    print(f"✅ Started tracking {data.get('phone_number')}")
                
                elif data.get("type") == "pong":
                    pass  # Heartbeat response
                
                else:
                    print(f"📨 Received: {data}")
        
        except websockets.exceptions.ConnectionClosed:
            print("🔌 Connection to server closed")
            self.is_connected = False
    
    def display_location_update(self, phone_number: str, location: dict):
        """Display location update"""
        print(f"\n📍 LIVE: {phone_number}")
        print(f"   Coordinates: {location['latitude']:.6f}, {location['longitude']:.6f}")
        print(f"   Accuracy: {location['accuracy']}m")
        print(f"   Time: {datetime.now().strftime('%H:%M:%S')}")
        print(f"   Battery: {location.get('battery', 'N/A')}%")
    
    async def track_device(self, phone_number: str, warrant_id: str = None):
        """Start tracking a device"""
        if not self.is_connected:
            print("❌ Not connected to server")
            return
        
        await self.websocket.send(json.dumps({
            "type": "tracking_request",
            "officer_id": self.officer_id,
            "phone_number": phone_number,
            "warrant_id": warrant_id,
            "timestamp": datetime.now().isoformat()
        }))
        
        if phone_number not in self.tracking_devices:
            self.tracking_devices.append(phone_number)
    
    async def get_device_location(self, phone_number: str):
        """Get current location of device"""
        if not self.is_connected:
            print("❌ Not connected to server")
            return
        
        await self.websocket.send(json.dumps({
            "type": "get_location",
            "phone_number": phone_number,
            "timestamp": datetime.now().isoformat()
        }))
    
    async def get_location_history(self, phone_number: str, limit: int = 50):
        """Get location history for device"""
        if not self.is_connected:
            print("❌ Not connected to server")
            return
        
        await self.websocket.send(json.dumps({
            "type": "get_history",
            "phone_number": phone_number,
            "limit": limit,
            "timestamp": datetime.now().isoformat()
        }))
    
    async def send_heartbeat(self):
        """Send heartbeat to keep connection alive"""
        if self.is_connected and self.websocket:
            try:
                await self.websocket.send(json.dumps({
                    "type": "ping",
                    "timestamp": datetime.now().isoformat()
                }))
            except:
                self.is_connected = False

async def interactive_client():
    print("\n" + "="*50)
    print("👮 POLICE TRACKING CLIENT")
    print("="*50)
    
    # Get officer ID
    officer_id = input("Enter your Officer ID: ").strip()
    if not officer_id:
        officer_id = "POL-001"
    
    # Get server URL
    server_url = input("Enter server URL [default: ws://localhost:8765]: ").strip()
    if not server_url:
        server_url = "ws://localhost:8765"
    
    # Create client
    client = PoliceTrackingClient(officer_id, server_url)
    
    # Connect to server
    await client.connect()
    
    # Start heartbeat
    asyncio.create_task(heartbeat_task(client))
    
    # Interactive menu
    while True:
        print("\n" + "="*50)
        print("MENU:")
        print("1. Track device")
        print("2. Get current location")
        print("3. Get location history")
        print("4. List tracking devices")
        print("5. Exit")
        print("="*50)
        
        choice = input("Select option (1-5): ").strip()
        
        if choice == "1":
            phone = input("Enter phone number to track: ").strip()
            warrant = input("Enter warrant ID (optional): ").strip() or None
            if phone:
                await client.track_device(phone, warrant)
        
        elif choice == "2":
            phone = input("Enter phone number: ").strip()
            if phone:
                await client.get_device_location(phone)
        
        elif choice == "3":
            phone = input("Enter phone number: ").strip()
            if phone:
                limit = input("Limit [default: 50]: ").strip()
                limit = int(limit) if limit.isdigit() else 50
                await client.get_location_history(phone, limit)
        
        elif choice == "4":
            print(f"📱 Tracking {len(client.tracking_devices)} devices:")
            for device in client.tracking_devices:
                print(f"   • {device}")
        
        elif choice == "5":
            print("👋 Exiting...")
            break
        
        else:
            print("❌ Invalid choice")

async def heartbeat_task(client: PoliceTrackingClient):
    """Send heartbeat every 30 seconds"""
    while True:
        await asyncio.sleep(30)
        await client.send_heartbeat()

if __name__ == "__main__":
    asyncio.run(interactive_client())