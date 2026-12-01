# Overview

The following is meant to be some sample code to show how an A3 client can be fetched from IDMS and used to make requests to IO (The Jupiter API). As an example it recursively fetches all the Campaigns records from the API.

# Instructions

`pip install -r requirements.txt`

Create a `.env` file in the root and paste in the contents of this Whisper secret: https://whisper.corp.apple.com/web-app/namespaces/growth-sdd/secrets/details/Jupiter-API-A3 (anyone viewing this repo should have access to that secret)

run `python test_client.py`

# set python venv
command + shift 
select interpretor path - ~/venv/bin/python
