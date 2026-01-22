#!/usr/bin/env python3
"""
Mock KLAM credentials for testing CLI options
"""
import json

# Mock valid AWS credentials response
mock_credentials = {
    "AWS_ACCESS_KEY_ID": "AKIAIOSFODNN7EXAMPLE",
    "AWS_SECRET_ACCESS_KEY": "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
    "AWS_SESSION_TOKEN": "FwoGZXIvYXdzEBQaDEXAMPLETOKENEXAMPLE",
    "klam_request_id": "test-request-12345"
}

print(json.dumps(mock_credentials))
