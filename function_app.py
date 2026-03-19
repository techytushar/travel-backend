import os
import logging
import azure.functions as func
import json

# Import FastAPI extensions
from azurefunctions.extensions.http.fastapi import Request, StreamingResponse
from fastapi import Response 

# Azure AI imports
from azure.identity.aio import DefaultAzureCredential
from azure.ai.projects.aio import AIProjectClient
from azure.ai.agents.models import (
    MessageDeltaChunk,
    RunStep,
    ThreadMessage,
    ThreadRun
)
from azure.ai.agents.models import AgentStreamEvent
from azure.core.exceptions import HttpResponseError
from auth import authenticate_request, get_firebase_app

app = func.FunctionApp(http_auth_level=func.AuthLevel.ANONYMOUS)

get_firebase_app()

@app.route(route="agent/stream", methods=[func.HttpMethod.POST])
async def agent_stream(req: Request):
    
    user, error_response = await authenticate_request(req)
    if error_response:
        return error_response
        
    try:
        req_body = await req.json()
    except Exception:
        return Response(content="Invalid JSON format.", status_code=400)

    user_message = req_body.get('message')
    if not user_message:
         return Response(content="Missing 'message' field.", status_code=400)

    # 2. Configuration
    endpoint = os.environ.get("AZURE_AI_PROJECT_ENDPOINT", "")
    agent_id = os.environ.get("AZURE_AI_AGENT_ID")
    
    if not agent_id:
        return Response(content="Server Error: AZURE_AI_AGENT_ID not set.", status_code=500)

    async def stream_generator():
        try:
            async with DefaultAzureCredential() as credential:
                async with AIProjectClient(endpoint=endpoint, credential=credential) as project_client:

                    # 1. Create a Thread 
                    thread = await project_client.agents.threads.create()

                    # 2. Add Message to Thread
                    await project_client.agents.messages.create(
                        thread_id=thread.id,
                        role="user",
                        content=user_message,
                    )
                    
                    # 3. Create Run and Stream (using .runs property)
                    # Note: We use 'create_stream' or just 'stream' depending on exact beta version. 
                    # 'stream' is the standard method name in the latest azure-ai-agents.
                    async with await project_client.agents.runs.stream(
                        thread_id=thread.id,
                        agent_id=agent_id
                    ) as stream:
                        async for event_type, event_data, func_return in stream:
                            logging.info(f"Streaming receive Event Type: {event_type}")
                            logging.info(f"Event Data: {str(event_data)[:100]}...")
                            logging.info(f"Event Function return: {func_return}\n")

                            # 🔹 Streaming text chunks
                            if isinstance(event_data, MessageDeltaChunk):
                                if event_data.text:
                                    yield event_data.text

                            # 🔹 Final message created
                            elif isinstance(event_data, ThreadMessage):
                                pass  # optional logging

                            # 🔹 Run lifecycle events
                            elif isinstance(event_data, ThreadRun):
                                pass

                            # 🔹 Tool execution steps
                            elif isinstance(event_data, RunStep):
                                pass

                            # 🔹 Stream errors
                            elif event_type == AgentStreamEvent.ERROR:
                                yield f"\n[Agent Error: {event_data}]"

                            # 🔹 Stream finished
                            elif event_type == AgentStreamEvent.DONE:
                                break

        except HttpResponseError as http_err:
            logging.error(f"Azure API Error: {http_err}")
            yield f"\n[Azure Error: {http_err.message}]"
        except Exception as e:
            logging.error(f"CRITICAL STREAM ERROR: {str(e)}")
            yield f"\n[System Error: {str(e)}]"

    return StreamingResponse(stream_generator(), media_type="text/plain")