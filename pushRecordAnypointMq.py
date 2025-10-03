# -*- coding: utf-8 -*-
"""
Created on Tue Oct 29 13:25:03 2024

@author: UOBASUB
"""

from flask import Flask, jsonify
import os
import uuid
import requests



# Initialize Flask app
app = Flask(__name__)

# Anypoint MQ configuration
#ANYPOINT_MQ_URL =""
AUTH_URL = ""
CLIENT_ID = ""
CLIENT_SECRET = ""

ORG_ID = ''
ENV_ID = ''
QueueName = ''


ANYPOINT_MQ_URL  = f""


# Specify the path to the file containing directory paths
DIRECTORY_FILE = "listofDirectory.txt"

def get_auth_token():
    """Get OAuth token from Anypoint with URL encoding."""
    # URL encode the client ID and secret to handle special characters
    
    client_id_encoded = CLIENT_ID
    client_secret_encoded = CLIENT_SECRET
    
    payload = {
        "grant_type": "client_credentials",
        "client_id": client_id_encoded,
        "client_secret": client_secret_encoded
    }
    
    try:
        response = requests.post(AUTH_URL, data=payload)
        response.raise_for_status()  # Raise an error for bad status codes
        token = response.json().get("access_token")
        if not token:
            raise ValueError("Failed to retrieve access token.")
        return token
    except requests.exceptions.RequestException as e:
        print(f"Error generating token: {e}")
        return None

def generate_file_records():
    """Read directories from file, generate records for each file."""
    file_records = []

    # Read directory paths from the file
    with open(DIRECTORY_FILE, 'r') as file:
        directories = file.read().splitlines()  # Read each line as a path and remove newline characters

    # Iterate over each directory path
    for directory in directories:
        if os.path.isdir(directory):
            for root, _, files in os.walk(directory):
                for file_name in files:
                    file_path = os.path.join(root, file_name)
                    transaction_id = str(uuid.uuid4())  # Generate unique transaction ID

                    # Create record for each file with a unique transaction ID
                    record = {
                        "transaction_id": transaction_id,
                        "file_name": file_name,
                        "file_path": file_path
                    }
                    file_records.append(record)
        else:
            print(f"Directory not found: {directory}")

    return file_records

def push_message_to_anypoint_mq(records):
    """Push each record to Anypoint MQ."""
    # Get an OAuth token
    token = get_auth_token()
    if not token:
        print("Failed to obtain OAuth token.")
        return

    # Set up headers with the retrieved token
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }

    # Send each record to Anypoint MQ
    for record in records:
        # Convert the body to a simple string format
        payload = {
            "body": f"Transaction ID: {record['transaction_id']}, File Name: {record['file_name']}, File Path: {record['file_path']}"
        }
        
        try:
            response = requests.put(ANYPOINT_MQ_URL+record['transaction_id'], headers=headers, json=payload)
            response.raise_for_status()  # Raise an error for bad status codes
            print("Message pushed successfully:", response.text)  # Use .text to handle non-JSON responses
        except requests.exceptions.RequestException as e:
            print(f"Error sending message to Anypoint MQ: {e}")
            

# Flask endpoint to process and push records
@app.route('/process-records', methods=['POST', 'GET'])
def process_records():
    try:
        # Generate records from directories
        records = generate_file_records()
        
        # Push records to Anypoint MQ
        push_message_to_anypoint_mq(records)
        
        return jsonify({"message": "Records processed and pushed successfully", "count": len(records)})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    # Running Flask on port default 5000
    app.run(host='0.0.0.0', port=9000)
