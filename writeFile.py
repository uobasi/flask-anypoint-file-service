# -*- coding: utf-8 -*-
"""
Created on Mon Oct 14 11:30:25 2024

@author: UOBASUB
"""

from flask import Flask, request, jsonify
import os
from functools import wraps
import base64

app = Flask(__name__)

CLIENT_ID = ""
CLIENT_SECRET = ""

# Directory to list files from
DIRECTORY_PATH = ''

# Authentication decorator to protect the endpoints
def require_auth(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Retrieve client_id and client_secret from headers
        client_id = request.headers.get('Client-ID')
        client_secret = request.headers.get('Client-Secret')

        print(f"Client ID: {client_id}")
        print(f"Client Secret: {client_secret}")

        # Validate Client ID and Client Secret
        if client_id != CLIENT_ID or client_secret != CLIENT_SECRET:
            return jsonify({"error": "Unauthorized access"}), 401

        return f(*args, **kwargs)
    return decorated_function


@app.route('/write-file', methods=['POST'])
@require_auth  # Apply the authentication decorator
def write_file():
    try:
        # Get the data from the request
        data = request.get_json()

        # Extract fileName, filePath, and base64 encoded fileContent
        fileName = data.get('fileName')
        filePath = data.get('filePath')
        fileContentBase64 = data.get('fileContent')  # Base64 encoded content

        # Check if all required data is provided
        if not all([fileName, filePath, fileContentBase64]):
            return jsonify({"message": "Missing fileName, filePath, or fileContent."}), 400

        # Ensure the directory exists
        if not os.path.exists(filePath):
            return jsonify({"message": f"Directory {filePath} does not exist."}), 400

        # Full path to the file
        fileFullPath = os.path.join(filePath, fileName)

        # Check if the file already exists
        if os.path.exists(fileFullPath):
            return jsonify({"message": f"File {fileName} already exists in the directory."}), 400

        # Decode the base64 encoded file content
        try:
            fileContentDecoded = base64.b64decode(fileContentBase64)
        except Exception as e:
            return jsonify({"message": f"Failed to decode base64 content: {str(e)}"}), 400

        # Write the decoded content to the file
        with open(fileFullPath, 'wb') as file:
            file.write(fileContentDecoded)

        return jsonify({"message": f"File {fileName} successfully written."}), 200
    

    except Exception as e:
        return jsonify({"message": str(e)}), 500


if __name__ == '__main__':
    # Running Flask on port default 5000
    app.run(host='0.0.0.0', port=5000)
