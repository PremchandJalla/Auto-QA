#!/usr/bin/env python3
"""
Development script to run the Flask app with auto-reload
"""
import os
import sys
from app import app, setup_ngrok
from config import config

if __name__ == '__main__':
    # Set environment
    env = os.getenv('FLASK_ENV', 'development')
    app.config.from_object(config[env])
    
    # Setup ngrok in development
    if env == 'development':
        setup_ngrok()
    
    # Run the app
    app.run(
        host='0.0.0.0',
        port=app.config['PORT'],
        debug=app.config['DEBUG']
    )
