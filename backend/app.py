from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import os
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins for simplicity in this demo
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChatRequest(BaseModel):
    message: str
    conversation_id: str | None = None

class ChatResponse(BaseModel):
    message: str
    conversation_id: str

# Attempt to import the client library. Since it is Pre-GA, we handle import errors gracefully.
try:
    from google.cloud import geminidataanalytics
    # Use the correct client class found in diagnostics
    client = geminidataanalytics.DataChatServiceClient()
    HAS_REAL_CLIENT = True
    logger.info("Successfully imported Conversational Analytics Client (DataChatServiceClient).")
except ImportError:
    logger.warning("google-cloud-geminidataanalytics not found. Using simulation mode.")
    HAS_REAL_CLIENT = False
except Exception as e:
    logger.warning(f"Failed to initialize Conversational Analytics Client: {e}. Using simulation mode.")
    HAS_REAL_CLIENT = False

@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    user_message = request.message
    conv_id = request.conversation_id or "default-conv-id"

    logger.info(f"Received message: {user_message} for conversation {conv_id}")

    if HAS_REAL_CLIENT:
        try:
            # We use the dataset provided by the user: gemini-in-bq-2.genius_ai_data
            project_id = "gemini-in-bq-2"
            location = "us-central1"
            dataset = "genius_ai_data"

            # In a real app, you would create a conversation or use an existing one resource name.
            conversation_name = f"projects/{project_id}/locations/{location}/conversations/{conv_id}"
            
            logger.info(f"Attempting real chat for project {project_id}, dataset {dataset}")
            
            # Using the chat method found in diagnostics
            # Using the correct schema for ChatRequest found in diagnostics:
            # It requires a context_provider (like inline_context) to be set.
            request_dict = {
                "parent": f"projects/{project_id}/locations/{location}",
                "inline_context": {
                    "datasource_references": {
                        "bq": {
                            "table_references": [
                                {
                                    "project_id": project_id,
                                    "dataset_id": dataset,
                                    "table_id": "v_sales_hourly_location"
                                }
                            ]
                        }
                    }
                },
                "messages": [{
                    "user_message": {
                        "text": user_message
                    }
                }]
            }
            
            try:
                response_stream = client.chat(request=request_dict)
                # Consume the stream and return full text
                full_response = ""
                
                msg_list = list(response_stream)
                
                for msg in msg_list:
                     # Check if it is a system message with final response text
                     sys_msg = getattr(msg, "system_message", None)
                     if sys_msg:
                         txt_msg = getattr(sys_msg, "text", None)
                         if txt_msg:
                             # Check text_type (usually an enum with a .name attribute)
                             text_type_obj = getattr(txt_msg, "text_type", None)
                             text_type_name = getattr(text_type_obj, "name", str(text_type_obj))
                             
                             if "FINAL_RESPONSE" in text_type_name:
                                 parts = getattr(txt_msg, "parts", [])
                                 for part in parts:
                                     full_response += str(part)
                
                # Fallback if parsing failed to find FINAL_RESPONSE
                if not full_response:
                     # Can now safely run over the list again
                     for msg in msg_list:
                          full_response += str(msg)
                
                if full_response:
                     # Strip markdown headers for plain text display
                     cleaned = full_response.replace('### ', '').replace('#### ', '').replace('## ', '').replace('# ', '')
                     return ChatResponse(message=cleaned.strip(), conversation_id=conv_id)
                else:
                     return ChatResponse(message="Real API returned empty response.", conversation_id=conv_id)
            except Exception as e:
                logger.error(f"Inner API exception: {e}")
                # Fallback to simulation if call fails, so UI stays alive
                ai_response = f"Real API Call failed: {e}. Falling back to simulation mode."
                return ChatResponse(message=ai_response, conversation_id=conv_id)
            
        except Exception as e:
            logger.error(f"Error calling real API: {e}")
            raise HTTPException(status_code=500, detail=f"API Error: {e}")
    else:
        # Simulation mode with Argolis Project ID
        ai_response = f"Simulation Mode (Project: gemini-in-bq-2): I received your message '{user_message}'. The Conversational Analytics API is not connected, but I can process your request if you set up the environment."
        if "sales" in user_message.lower():
            ai_response = "Simulation Mode (Project: gemini-in-bq-2): Looking at your sales data in BigQuery... Total sales for Q1 2026 were $1.2M, up 15% from last year."
        elif "customer" in user_message.lower():
            ai_response = "Simulation Mode (Project: gemini-in-bq-2): Analyzing customer trends... We see a 10% increase in retention rate."
        
        return ChatResponse(message=ai_response, conversation_id=conv_id)

# Serve static files from the frontend directory.
# We mount this at the end so it doesn't mask other routes like /chat or /health if mounted at root.
# However, if mounted at root "/", it might mask other things if we are not careful.
# In FastAPI, routes are checked in order. So /chat and /health are checked first.
frontend_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "frontend")
app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="static")

@app.get("/health")
async def health():
    return {"status": "healthy", "client_connected": HAS_REAL_CLIENT}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
