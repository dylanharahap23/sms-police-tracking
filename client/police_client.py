"""
POLICE TRACKING CLIENT - Untuk track device
"""

import asyncio
import websockets
import json
from datetime import datetime

class PoliceClient:
    def __init__(self, officer_id: str, server_url: str = "ws://localhost:8765"):
        self.officer_id = officer_id
        self.server_url = server_url
        self.websocket = None
        self.is_connected = False
        self.tracking_devices = []
        self.location_history = {}
    
    async def connect(self):
        """Connect ke tracking server"""
        print(f"\n👮 Connecting officer {self.officer_id} to {self.server_url}...")
        
        try:
            self.websocket = await websockets.connect(self.server_url)
            
            # Register sebagai police officer
            await self.websocket.send(json.dumps({
                "type": "register",
                "connection_type": "police",
                "officer_id": self.officer_id
            }))
            
            response = await self.websocket.recv()
            print(f"✅ Connected! Server response: {response}")
            self.is_connected = True
            
            # Start listening for location updates
            asyncio.create_task(self.listen_for_updates())
            
            return True
            
        except Exception as e:
            print(f"❌ Connection failed: {e}")
            return False
    
    async def listen_for_updates(self):
        """Listen for location updates from server"""
        try:
            async for message in self.websocket:
                data = json.loads(message)
                
                if data.get("type") == "location_update":
                    phone = data.get("phone_number")
                    location = data.get("location")
                    
                    # Store in history
                    if phone not in self.location_history:
                        self.location_history[phone] = []
                    
                    self.location_history[phone].append({
                        "location": location,
                        "timestamp": data.get("timestamp", datetime.now().isoformat())
                    })
                    
                    # Keep only last 50 locations
                    if len(self.location_history[phone]) > 50:
                        self.location_history[phone].pop(0)
                    
                    # Display update
                    self.display_location(phone, location)
                
                elif data.get("type") == "current_location":
                    print(f"\n📍 CURRENT LOCATION:")
                    print(json.dumps(data, indent=2))
                
                elif data.get("type") == "tracking_started":
                    print(f"\n✅ Started tracking: {data.get('phone_number')}")
                
                elif data.get("type") == "pong":
                    pass  # Heartbeat
                
                else:
                    print(f"📨 Received: {data}")
        
        except Exception as e:
            print(f"🔌 Disconnected: {e}")
            self.is_connected = False
    
    def display_location(self, phone_number: str, location: dict):
        """Display location update"""
        print(f"\n" + "📍" * 30)
        print(f"📍 LIVE TRACKING: {phone_number}")
        print("📍" * 30)
        print(f"   Coordinates: {location['latitude']:.6f}, {location['longitude']:.6f}")
        print(f"   Accuracy: {location['accuracy']} meters")
        print(f"   Speed: {location.get('speed', 0):.1f} km/h")
        print(f"   Battery: {location.get('battery', 'N/A')}%")
        print(f"   Time: {datetime.now().strftime('%H:%M:%S')}")
        print(f"   Last Update: {location.get('timestamp', 'N/A')}")
        
        # Google Maps link
        maps_url = f"https://www.google.com/maps?q={location['latitude']},{location['longitude']}"
        print(f"   🗺️  Google Maps: {maps_url}")
        
        # Jika ada history, show movement
        if phone_number in self.location_history:
            history = self.location_history[phone_number]
            if len(history) > 1:
                prev = history[-2]["location"]
                lat_diff = location["latitude"] - prev["latitude"]
                lng_diff = location["longitude"] - prev["longitude"]
                
                if abs(lat_diff) > 0.0001 or abs(lng_diff) > 0.0001:
                    print(f"   🚗 Movement: {lat_diff*100000:.1f}m N/S, {lng_diff*100000:.1f}m E/W")
    
    async def track_device(self, phone_number: str, warrant_id: str = None):
        """Start tracking a device"""
        if not self.is_connected:
            print("❌ Not connected to server")
            return False
        
        print(f"\n🔍 Sending tracking request for {phone_number}...")
        
        await self.websocket.send(json.dumps({
            "type": "tracking_request",
            "officer_id": self.officer_id,
            "phone_number": phone_number,
            "warrant_id": warrant_id
        }))
        
        if phone_number not in self.tracking_devices:
            self.tracking_devices.append(phone_number)
        
        return True
    
    async def get_current_location(self, phone_number: str):
        """Get current location of a device"""
        if not self.is_connected:
            print("❌ Not connected to server")
            return
        
        await self.websocket.send(json.dumps({
            "type": "get_location",
            "phone_number": phone_number
        }))
    
    async def disconnect(self):
        """Disconnect dari server"""
        if self.websocket:
            await self.websocket.close()
        self.is_connected = False
        print("\n🔌 Disconnected from server")

async def interactive_mode():
    """Interactive police client"""
    print("=" * 60)
    print("👮 POLICE TRACKING CLIENT - Law Enforcement")
    print("=" * 60)
    
    # Get officer info
    officer_id = input("Enter your Officer ID [POL-001]: ").strip()
    if not officer_id:
        officer_id = "POL-001"
    
    server_url = input("Enter server URL [ws://localhost:8765]: ").strip()
    if not server_url:
        server_url = "ws://localhost:8765"
    
    print(f"\n👮 Officer: {officer_id}")
    print(f"📡 Server: {server_url}")
    
    # Create client
    client = PoliceClient(officer_id, server_url)
    
    # Connect to server
    if not await client.connect():
        print("❌ Failed to connect. Exiting...")
        return
    
    print("\n" + "=" * 40)
    print("POLICE TRACKING SYSTEM READY")
    print("=" * 40)
    
    # Interactive menu
    while True:
        print("\n" + "━" * 40)
        print("📋 MENU:")
        print("1. Track device")
        print("2. Get current location")
        print("3. List tracking devices")
        print("4. Show location history")
        print("5. Exit")
        print("━" * 40)
        
        choice = input("Select option (1-5): ").strip()
        
        if choice == "1":
            phone = input("Enter phone number to track: ").strip()
            warrant = input("Warrant ID (optional): ").strip() or None
            
            if phone:
                await client.track_device(phone, warrant)
        
        elif choice == "2":
            phone = input("Enter phone number: ").strip()
            if phone:
                await client.get_current_location(phone)
        
        elif choice == "3":
            print(f"\n📱 Currently tracking {len(client.tracking_devices)} devices:")
            for idx, device in enumerate(client.tracking_devices, 1):
                print(f"   {idx}. {device}")
        
        elif choice == "4":
            phone = input("Enter phone number: ").strip()
            if phone and phone in client.location_history:
                history = client.location_history[phone]
                print(f"\n📊 Location history for {phone} (last {len(history)} updates):")
                for idx, loc in enumerate(history[-10:], 1):  # Last 10
                    lat = loc["location"]["latitude"]
                    lng = loc["location"]["longitude"]
                    time = loc["timestamp"][11:19] if "timestamp" in loc else "N/A"
                    print(f"   {idx}. {lat:.6f}, {lng:.6f} at {time}")
            else:
                print(f"❌ No history for {phone}")
        
        elif choice == "5":
            print("\n👋 Exiting police tracking system...")
            await client.disconnect()
            break
        
        else:
            print("❌ Invalid choice. Please select 1-5.")

if __name__ == "__main__":
    asyncio.run(interactive_mode())