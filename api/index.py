from fastapi import FastAPI, File, UploadFile
from vercel_blob import put
import json
import sys
import os

# Add the root directory to the python path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Now we can import from the root directory
from performance_max_themes import generate_performance_max_themes_from_blob
from keyword_processing import run_keyword_processor
from shopping_cpc_bids import calculate_shopping_cpc_bids_from_blob

app = FastAPI()

@app.get("/api/hello")
def hello_world():
    return {"message": "Hello, World!"}

@app.post("/api/upload-config")
async def upload_config(file: UploadFile = File(...)):
    try:
        contents = await file.read()
        blob = put('config.yaml', contents, {'access': 'public'})
        return {"message": "Configuration file uploaded successfully!", "blob": blob}
    except Exception as e:
        return {"message": f"Failed to upload file: {str(e)}"}, 500

@app.get("/api/run-pmax-themes")
async def run_pmax_themes():
    themes = await generate_performance_max_themes_from_blob()
    if "error" in themes:
        return themes, 500
    return themes

@app.get("/api/run-processing")
async def run_processing():
    result = await run_keyword_processor()
    if "error" in result:
        return result, 500
    return result

@app.get("/api/run-shopping-bids")
async def run_shopping_bids():
    result = await calculate_shopping_cpc_bids_from_blob()
    if "error" in result:
        return result, 500
    return result
