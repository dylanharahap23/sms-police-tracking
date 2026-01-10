"""
DEVICE SIMULATOR - Untuk simulate HP share lokasi
"""

import asyncio
import websockets
import json
import random
from datetime import datetime

class DeviceSimulator:
    def __init__(self, phone_number: str, server_url: str = "ws://localhost:8765"):
        self.phone_number = phone_number
        self.server_url = server_url
        self.websocket = None
        self.is_connected = False
        
        # Lokasi awal (Tangerang)
        self.base_location = {
            "latitude": -6.1781,
            "longitude": 106.6300,
            "accuracy": 15
        }
    
    async def connect(self):
        """Connect ke tracking server"""
        print(f"\n📱 Connecting {self.phone_number} to {self.server_url}...")
        
        try:
            self.websocket = await websockets.connect(self.server_url)
            
            # Register sebagai device
            await self.websocket.send(json.dumps({
                "type": "register",
                "connection_type": "device",
                "phone_number": self.phone_number
            }))
            
            response = await self.websocket.recv()
            print(f"✅ Connected! Server response: {response}")
            self.is_connected = True
            
            # Start listening for notifications
            asyncio.create_task(self.listen_for_messages())
            
            return True
            
        except Exception as e:
            print(f"❌ Connection failed: {e}")
            return False
    
    async def listen_for_messages(self):
        """Listen for messages from server"""
        try:
            async for message in self.websocket:
                data = json.loads(message)
                
                if data.get("type") == "tracking_notification":
                    print(f"\n" + "⚠️" * 50)
                    print("⚠️   TRACKING NOTIFICATION! ⚠️")
                    print("⚠️" * 50)
                    print(f"Officer ID: {data.get('officer_id')}")
                    print(f"Warrant ID: {data.get('warrant_id', 'N/A')}")
                    print(f"Message: {data.get('message')}")
                    print(f"Time: {datetime.now().strftime('%H:%M:%S')}")
                    print("⚠️" * 50 + "\n")
                
                elif data.get("type") == "pong":
                    pass  # Heartbeat response
                
                else:
                    print(f"📨 Received: {data}")
        
        except Exception as e:
            print(f"🔌 Disconnected: {e}")
            self.is_connected = False
    
    async def share_location(self, interval=5):
        """Start sharing location periodically"""
        if not self.is_connected:
            print("❌ Not connected to server")
            return
        
        print(f"\n📍 Started sharing location every {interval} seconds")
        print("Press Ctrl+C to stop\n")
        
        update_count = 0
        try:
            while self.is_connected:
                # Generate location dengan sedikit pergerakan
                location = self.generate_location()
                
                # Send to server
                await self.websocket.send(json.dumps({
                    "type": "location_update",
                    "phone_number": self.phone_number,
                    "location": location
                }))
                
                update_count += 1
                print(f"📤 Update #{update_count}: {location['latitude']:.6f}, {location['longitude']:.6f} "
                      f"(Acc: {location['accuracy']}m, Speed: {location['speed']:.1f} km/h)")
                
                # Pindah sedikit setiap 10 update
                if update_count % 10 == 0:
                    self.base_location["latitude"] += random.uniform(-0.001, 0.001)
                    self.base_location["longitude"] += random.uniform(-0.001, 0.001)
                    print(f"🔄 Changed direction...")
                
                await asyncio.sleep(interval)
                
        except KeyboardInterrupt:
            print("\n🛑 Location sharing stopped")
        except Exception as e:
            print(f"❌ Error sharing location: {e}")
    
    def generate_location(self):
        """Generate realistic location data"""
        return {
            "latitude": self.base_location["latitude"] + random.uniform(-0.0001, 0.0001),
            "longitude": self.base_location["longitude"] + random.uniform(-0.0001, 0.0001),
            "accuracy": random.randint(10, 30),
            "altitude": random.uniform(0, 100),
            "speed": random.uniform(0, 10),
            "heading": random.uniform(0, 360),
            "battery": random.randint(20, 100),
            "timestamp": datetime.now().isoformat(),
            "provider": "GPS"
        }
    
    async def disconnect(self):
        """Disconnect dari server"""
        if self.websocket:
            await self.websocket.close()
        self.is_connected = False
        print("🔌 Disconnected from server")

async def main():
    print("=" * 60)
    print("📱 DEVICE SIMULATOR - Police Tracking System")
    print("=" * 60)
    
    # Input configuration
    phone_number = input("Enter your phone number [081213685662]: ").strip()
    if not phone_number:
        phone_number = "081213685662"
    
    server_url = input("Enter server URL [ws://localhost:8765]: ").strip()
    if not server_url:
        server_url = "ws://localhost:8765"
    
    print(f"\n📡 Configuration:")
    print(f"   Phone: {phone_number}")
    print(f"   Server: {server_url}")
    
    # Set custom location
    print("\n📍 Enter your starting location (or press Enter for Tangerang):")
    lat_input = input(f"   Latitude [-6.1781]: ").strip()
    lng_input = input(f"   Longitude [106.6300]: ").strip()
    
    # Create device
    device = DeviceSimulator(phone_number, server_url)
    
    if lat_input:
        device.base_location["latitude"] = float(lat_input)
    if lng_input:
        device.base_location["longitude"] = float(lng_input)
    
    print(f"\n📍 Starting at: {device.base_location['latitude']:.4f}, {device.base_location['longitude']:.4f}")
    
    # Connect to server
    if not await device.connect():
        print("❌ Failed to connect. Exiting...")
        return
    
    # Start sharing location
    asyncio.create_task(device.share_location(interval=3))
    
    # Keep running
    try:
        # Wait for Ctrl+C
        await asyncio.Event().wait()
    except KeyboardInterrupt:
        print("\n🛑 Stopping device simulator...")
        await device.disconnect()

if __name__ == "__main__":
    asyncio.run(main())