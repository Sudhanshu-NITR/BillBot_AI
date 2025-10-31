import os
import uuid
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from agents.conversational_agent import ConversationalAgent

agent_sessions = {}
app = Flask(__name__, static_folder="../frontend/dist", static_url_path="")
CORS(app)

@app.route('/api/chat', methods=['POST'])
def chat():
    data = request.get_json()
    user_input = data.get('message')
    session_id = data.get('session_id')
    if not user_input:
        return jsonify({"error": "No message provided"}), 400
    if not session_id or session_id not in agent_sessions:
        session_id = str(uuid.uuid4())
        agent_sessions[session_id] = ConversationalAgent(session_id)
        print(f"New session created: {session_id}")
    agent = agent_sessions[session_id]
    response = agent.run(user_input)
    return jsonify({"response": response, "session_id": session_id})


@app.route('/api/download', methods=['GET'])
def download_file():
    """Endpoint to download a file from the server."""
    file_path = request.args.get('path')
    if not file_path:
        return jsonify({"error": "Missing file path"}), 400

    # Security check: ensure the path is within the 'Processed' directory
    safe_directory = os.path.abspath('Processed')
    requested_path = os.path.abspath(file_path)

    if not requested_path.startswith(safe_directory):
        return jsonify({"error": "Access denied"}), 403

    if os.path.exists(requested_path):
        return os.send_file(requested_path, as_attachment=True)
    else:
        return jsonify({"error": "File not found"}), 404


@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def serve(path):
    if path != "" and os.path.exists(app.static_folder + '/' + path):
        return send_from_directory(app.static_folder, path)
    else:
        return send_from_directory(app.static_folder, 'index.html')

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True, use_reloader=False)