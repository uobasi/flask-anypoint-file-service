# -*- coding: utf-8 -*-
"""
Created on Thu Nov  7 20:39:42 2024

@author: UOBASUB
"""

from flask import Flask, render_template, request, jsonify
import requests
import time
import os
import base64

# Configuration for Anypoint MQ
ORG_ID = ''
ENV_ID = ''
QueueName = ''
CLIENT_ID = ''
CLIENT_SECRET = ''
AUTH_URL = "https://anypoint.mulesoft.com/accounts/api/v2/oauth2/token"

app = Flask(__name__)

def get_auth_token():
    """Fetch OAuth token from Anypoint."""
    payload = {
        "grant_type": "client_credentials",
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET
    }
    response = requests.post(AUTH_URL, data=payload)
    response.raise_for_status()
    token = response.json().get("access_token")
    if not token:
        raise ValueError("Failed to retrieve access token.")
    return token

def poll_anypoint_queue():
    """Poll messages from the Anypoint queue once and return results."""
    token = get_auth_token()
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }

    QUEUE_URL = f"https://mq-us-east-1.anypoint.mulesoft.com/api/v1/organizations/{ORG_ID}/environments/{ENV_ID}/destinations/{QueueName}/messages?pollingTime=10000&batchSize=10&lockTtl=20000"
    response = requests.get(QUEUE_URL, headers=headers)

    results = []
    if response.status_code == 200:
        messages = response.json()
        for message in messages:
            messageId = message['headers']['messageId']
            lockId = message['headers']['lockId']
            
            # Parse message body into a dictionary
            message_dict = {}
            for part in message['body'].split(', '):
                key, value = part.split(': ', 1)
                message_dict[key.strip()] = value.strip()
            
            if not os.path.exists(message_dict['File Path']):
                results.append({"status": "error", "message": f"Directory {message_dict['File Path']} does not exist."})
                continue
            
            try:
                with open(message_dict['File Path'], 'rb') as file:
                    file_content = file.read()
                    encoded_content = base64.b64encode(file_content).decode('utf-8')
                    
                newMessage = {
                    "fileName": message_dict['File Name'],
                    "filePath": message_dict['File Path'],
                    "fileContent": encoded_content
                }
                gatewayUrl = f"https://mule-gateway-poc.pgi.pearsondev.tech/file-gateway-service/{message_dict['File Name']}"
                gatewayheaders = {"Content-Type": "application/json"} 
                
                gateway_response = requests.post(gatewayUrl, json=newMessage, headers=gatewayheaders)
                
                if gateway_response.status_code == 200:
                    results.append({"status": "success", "message": f"File {message_dict['File Name']} sent successfully"})
                else:
                    results.append({"status": "error", "message": f"Failed to send file {message_dict['File Name']}", "details": gateway_response.text})
            
            except Exception as e:
                results.append({"status": "error", "message": f"Failed to read or encode file: {str(e)}"})
                continue
            
            # Delete the message after processing
            deleteURL = f"https://mq-us-east-1.anypoint.mulesoft.com/api/v1/organizations/{ORG_ID}/environments/{ENV_ID}/destinations/{QueueName}/messages"
            delete_payload = [{"messageId": messageId, "lockId": lockId}]
            delete_response = requests.delete(deleteURL, headers=headers, json=delete_payload)
            
            if delete_response.status_code == 204 or delete_response.status_code == 200:
                results.append({"status": "success", "message": f"Message {messageId} deleted successfully."})
            else:
                results.append({"status": "error", "message": f"Failed to delete message {messageId}", "details": delete_response.text})
    else:
        results.append({"status": "error", "message": "Failed to retrieve messages", "details": response.text})

    return results


@app.route('/poll-queue', methods=['POST', 'GET'])
def poll_queue():
    """Endpoint to trigger polling and processing."""
    results = poll_anypoint_queue()
    return jsonify({"status": "log", "last_result": results[-1]})
    #return render_template('index.html', results=results)

if __name__ == "__main__":
    app.run(debug=False)
