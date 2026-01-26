#!/usr/bin/env python3
"""
Test script for ConnectionLogger and uptime tracking
"""

import sys
import os
import time
import json
from datetime import datetime, timedelta

# Add the app directory to path
sys.path.insert(0, '/home/anthony/Applications/vpn-launcher')

from vpn_launcher import ConnectionLogger

def test_logger():
    print("Testing ConnectionLogger...\n")
    
    app_dir = os.path.expanduser('~/Applications/vpn-launcher')
    logger = ConnectionLogger(app_dir)
    
    # Test 1: Log a connect event
    print("Test 1: Logging connect event...")
    logger.log_connect()
    print("✓ Connect event logged\n")
    
    # Test 2: Simulate a connection and log disconnect
    print("Test 2: Logging disconnect event with duration...")
    time.sleep(2)  # Simulate a 2-second connection
    logger.log_disconnect("0h 14m 19s")
    print("✓ Disconnect event logged\n")
    
    # Test 2b: Log an error event
    print("Test 2b: Logging error event...")
    logger.log_error("Connection timeout: failed to establish VPN tunnel")
    print("✓ Error event logged\n")
    
    # Test 3: Read and display today's log
    print("Test 3: Reading today's log file...")
    log_file = logger.get_log_file_path()
    if os.path.exists(log_file):
        with open(log_file, 'r') as f:
            events = json.load(f)
        print(f"Log file location: {log_file}")
        print(f"Number of events: {len(events)}")
        print("Events:")
        for event in events:
            if event['event'] == 'error':
                print(f"  - {event['event']}: {event['timestamp']} - {event['message']}")
            elif event['event'] == 'connect':
                print(f"  - {event['event']}: {event['timestamp']}")
            elif event['event'] == 'disconnect':
                print(f"  - {event['event']}: {event['timestamp']} (duration: {event['duration']}s)")
        print()
    
    # Test 4: Test cleanup (create old log files)
    print("Test 4: Testing log cleanup (files older than 5 days)...")
    log_dir = logger.log_dir
    
    # Create a mock old log file
    old_date = (datetime.now() - timedelta(days=6))
    old_filename = f"connection_log_{old_date.strftime('%Y-%m-%d')}.json"
    old_filepath = os.path.join(log_dir, old_filename)
    
    # Create the old file
    with open(old_filepath, 'w') as f:
        json.dump([{"event": "old", "timestamp": old_date.isoformat()}], f)
    
    print(f"Created old log file: {old_filename}")
    
    # List files before cleanup
    files_before = os.listdir(log_dir)
    print(f"Files before cleanup: {files_before}")
    
    # Run cleanup
    logger.cleanup_old_logs()
    
    # List files after cleanup
    files_after = os.listdir(log_dir)
    print(f"Files after cleanup: {files_after}")
    
    if old_filename not in files_after:
        print("✓ Old log file successfully removed\n")
    else:
        print("✗ Old log file was not removed\n")
    
    print("All tests completed!")

if __name__ == "__main__":
    test_logger()
