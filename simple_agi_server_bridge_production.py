#!/usr/bin/env python3
"""
Production AGI Server with Call Bridging Support for Render Deployment
This server handles incoming calls and creates bridges between softphones and web interface users
"""

import socket
import threading
import time
import requests
import json
import logging
import uuid
import os
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class AGIServerBridge:
    def __init__(self):
        # Get configuration from environment variables
        self.host = os.getenv('AGI_HOST', '0.0.0.0')
        self.port = int(os.getenv('AGI_PORT', '5001'))
        self.flask_url = os.getenv('FLASK_WEB_URL', 'http://127.0.0.1:5000')
        self.server_socket = None
        self.running = False
        
        logger.info(f"AGI Bridge Server Configuration:")
        logger.info(f"  Host: {self.host}")
        logger.info(f"  Port: {self.port}")
        logger.info(f"  Flask URL: {self.flask_url}")
        
    def start(self):
        """Start the AGI server"""
        try:
            logger.info(f"Starting AGI Bridge Server on {self.host}:{self.port}")
            logger.info(f"Flask integration URL: {self.flask_url}")
            
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.server_socket.bind((self.host, self.port))
            self.server_socket.listen(5)
            
            self.running = True
            logger.info(f"AGI Bridge Server started successfully")
            
            # Start server in main thread
            self._accept_connections()
            
        except Exception as e:
            logger.error(f"Failed to start AGI Bridge Server: {e}")
            return False
        
        return True
    
    def _accept_connections(self):
        """Accept incoming AGI connections"""
        logger.info("Waiting for AGI connections...")
        
        while self.running:
            try:
                logger.debug("Calling accept()...")
                client_socket, address = self.server_socket.accept()
                logger.info(f"AGI connection accepted from {address}")
                
                # Handle connection in main thread
                self._handle_agi_connection(client_socket, address)
                
            except Exception as e:
                if self.running:
                    logger.error(f"Error accepting AGI connection: {e}")
                else:
                    break
    
    def _handle_agi_connection(self, client_socket, address):
        """Handle individual AGI connection"""
        try:
            logger.info(f"Handling AGI connection from {address}")
            
            # Read AGI environment variables
            agi_vars = {}
            logger.debug("Reading AGI environment variables...")
            
            # Read all data first
            data = b""
            while True:
                chunk = client_socket.recv(1024)
                if not chunk:
                    break
                data += chunk
                logger.debug(f"Received chunk: {chunk}")
                
                # Check if we have the end marker (double newline)
                if b'\n\n' in data:
                    break
            
            logger.debug(f"Total data received: {data}")
            
            # Decode and split into lines
            lines = data.decode('utf-8').split('\n')
            logger.debug(f"Split into {len(lines)} lines")
            
            for line in lines:
                line = line.strip()
                logger.debug(f"Processing line: '{line}'")
                
                if not line:  # Empty line marks end of environment variables
                    logger.debug("Empty line found, end of environment variables")
                    break
                
                if ':' in line:
                    key, value = line.split(':', 1)
                    agi_vars[key.strip()] = value.strip()
                    logger.debug(f"Parsed AGI variable: {key.strip()} = {value.strip()}")
            
            logger.info(f"AGI variables: {agi_vars}")
            
            # Process the AGI request
            logger.info("Processing AGI request...")
            
            # Extract call information
            caller_id = agi_vars.get('agi_callerid', 'Unknown')
            extension = agi_vars.get('agi_extension', '1412')
            unique_id = agi_vars.get('agi_uniqueid', str(uuid.uuid4()))
            channel = agi_vars.get('agi_channel', '')
            call_id = f"bridge_{unique_id}_{int(time.time())}"
            
            logger.info(f"AGI call received - Caller: {caller_id}, Extension: {extension}, Channel: {channel}, Call ID: {call_id}")
            
            # Notify Flask app about the incoming call
            self._notify_flask_app(caller_id, extension, unique_id, channel, call_id)
            
            # Send bridge commands to keep call alive
            self._send_bridge_commands(client_socket, channel, call_id)
            
            # Return success response to Asterisk
            response = "200 result=0\n"
            logger.debug(f"Sending response: {response}")
            client_socket.send(response.encode())
            
            logger.info("AGI request processed successfully")
            
        except Exception as e:
            logger.error(f"Error handling AGI connection: {e}")
            import traceback
            traceback.print_exc()
        finally:
            logger.debug("Closing AGI connection")
            client_socket.close()
    
    def _send_bridge_commands(self, client_socket, channel, call_id):
        """Send bridge commands to keep call alive and handle bridging"""
        try:
            logger.info(f"Sending bridge commands for call {call_id}")
            
            # Send commands to keep the call alive
            commands = [
                "EXEC Answer",
                "EXEC Wait 1",
                "EXEC Set BRIDGE_CALL_ID=" + call_id,
                "EXEC Set BRIDGE_STATUS=ready"
            ]
            
            for command in commands:
                logger.debug(f"Sending command: {command}")
                client_socket.send(f"{command}\n".encode())
                time.sleep(0.1)
            
            logger.info(f"Bridge commands sent for call {call_id}")
            
        except Exception as e:
            logger.error(f"Error sending bridge commands: {e}")
    
    def _notify_flask_app(self, caller_id, extension, unique_id, channel, call_id):
        """Notify Flask app about incoming call via HTTP"""
        try:
            # Prepare call data
            call_data = {
                'callerid': caller_id,
                'extension': extension,
                'uniqueid': unique_id,
                'channel': channel,
                'call_id': call_id,
                'timestamp': time.time(),
                'bridge_ready': True
            }
            
            logger.info(f"Notifying Flask app about bridge call: {call_data}")
            
            # Send HTTP request to Flask app
            response = requests.post(
                f"{self.flask_url}/asterisk/extension1412",
                data=call_data,
                timeout=10
            )
            
            if response.status_code == 200:
                logger.info(f"Successfully notified Flask app about bridge call {call_id}")
                logger.debug(f"Flask response: {response.text}")
            else:
                logger.warning(f"Flask app returned status {response.status_code}: {response.text}")
                
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to notify Flask app: {e}")
        except Exception as e:
            logger.error(f"Unexpected error notifying Flask app: {e}")
    
    def bridge_call(self, call_id, target_channel):
        """Bridge a call to another channel"""
        try:
            logger.info(f"Bridging call {call_id} to channel {target_channel}")
            
            # This would typically involve AMI commands
            # For now, we'll just log the request
            logger.info(f"Bridge request: {call_id} -> {target_channel}")
            
            return True
            
        except Exception as e:
            logger.error(f"Error bridging call {call_id}: {e}")
            return False
    
    def stop(self):
        """Stop the AGI server"""
        logger.info("Stopping AGI Bridge Server...")
        self.running = False
        if self.server_socket:
            self.server_socket.close()
        logger.info("AGI Bridge Server stopped")

def main():
    """Main function for production deployment"""
    logger.info("Starting AGI Bridge Server for production...")
    
    server = AGIServerBridge()
    
    try:
        server.start()
    except KeyboardInterrupt:
        logger.info("Received interrupt signal...")
        server.stop()
    except Exception as e:
        logger.error(f"Server error: {e}")
        server.stop()

if __name__ == "__main__":
    main()
