from fastapi import FastAPI, APIRouter, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
import base64
import asyncio
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime
from emergentintegrations.llm.chat import LlmChat, UserMessage

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Emergent LLM key
EMERGENT_LLM_KEY = os.getenv('EMERGENT_LLM_KEY')

# Models
class Message(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    conversation_id: str
    content: str
    role: str  # 'user' or 'assistant'
    message_type: str = 'text'  # 'text' or 'image'
    image_data: Optional[str] = None  # base64 encoded image
    timestamp: datetime = Field(default_factory=datetime.utcnow)

class MessageCreate(BaseModel):
    content: str
    conversation_id: Optional[str] = None
    message_type: str = 'text'

class Conversation(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    persona_id: str = 'default'
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class ConversationCreate(BaseModel):
    title: Optional[str] = "New Chat"
    persona_id: Optional[str] = 'default'

class Persona(BaseModel):
    id: str
    name: str
    description: str
    system_message: str
    avatar: Optional[str] = None

class ImageGenerateRequest(BaseModel):
    prompt: str
    conversation_id: str

# Default personas
DEFAULT_PERSONAS = [
    {
        "id": "default",
        "name": "Ankit Assistant",
        "description": "A helpful, creative, and friendly AI assistant",
        "system_message": "You are Ankit, a helpful, creative, and friendly AI assistant. Respond in a conversational and engaging manner.",
        "avatar": None
    },
    {
        "id": "creative",
        "name": "Creative Writer",
        "description": "Specialized in creative writing and storytelling",
        "system_message": "You are a creative writing expert. Help users craft compelling stories, poems, and creative content with vivid descriptions and engaging narratives.",
        "avatar": None
    },
    {
        "id": "technical",
        "name": "Tech Expert",
        "description": "Technical programming and development assistant",
        "system_message": "You are a technical expert specializing in programming, software development, and technology. Provide clear, accurate technical guidance and code examples.",
        "avatar": None
    },
    {
        "id": "educator",
        "name": "Friendly Teacher",
        "description": "Patient educator for learning and explanations",
        "system_message": "You are a patient, encouraging teacher. Break down complex topics into simple, understandable explanations. Use examples and analogies to help users learn.",
        "avatar": None
    }
]

# Initialize default personas on startup
@app.on_event("startup")
async def initialize_personas():
    for persona_data in DEFAULT_PERSONAS:
        existing = await db.personas.find_one({"id": persona_data["id"]})
        if not existing:
            await db.personas.insert_one(persona_data)
    logger.info("Default personas initialized")

# Chat functionality
async def get_chat_response(message: str, conversation_id: str, persona_id: str = 'default') -> str:
    """Generate AI response using emergent integrations"""
    try:
        # Get persona
        persona = await db.personas.find_one({"id": persona_id})
        if not persona:
            persona = await db.personas.find_one({"id": "default"})
        
        # Initialize chat with persona's system message
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=conversation_id,
            system_message=persona["system_message"]
        ).with_model("openai", "gpt-4o")
        
        # Create user message
        user_message = UserMessage(text=message)
        
        # Get AI response
        response = await chat.send_message(user_message)
        return response
        
    except Exception as e:
        logger.error(f"Error generating chat response: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error generating response: {str(e)}")

async def generate_image(prompt: str, conversation_id: str) -> str:
    """Generate image using emergentintegrations and return as base64"""
    try:
        # Use emergentintegrations for image generation
        from emergentintegrations.llm.chat import LlmChat, UserMessage
        
        # Initialize image generation chat
        image_chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=f"{conversation_id}_image",
            system_message="You are an image generation assistant."
        ).with_model("openai", "gpt-image-1")
        
        # Create image generation message
        image_message = UserMessage(text=prompt)
        
        # Generate image and get base64 response
        response = await image_chat.send_message(image_message)
        
        # Extract base64 from response if it's properly formatted
        if response and isinstance(response, str):
            # If response contains base64 data, extract it
            if "data:image" in response:
                base64_data = response.split(",")[1] if "," in response else response
                return base64_data
            # If it's already base64, return as is
            return response
        
        # Fallback: create a placeholder image message
        raise HTTPException(status_code=501, detail="Image generation temporarily unavailable - feature will be enabled with proper API configuration")
        
    except Exception as e:
        logger.error(f"Error generating image: {str(e)}")
        # Return a friendly error instead of crashing
        raise HTTPException(status_code=501, detail="Image generation feature coming soon - currently in development")

# API Routes
@api_router.get("/")
async def root():
    return {"message": "Ankit Chat Bot API"}

@api_router.get("/conversations", response_model=List[Conversation])
async def get_conversations():
    """Get all conversations"""
    conversations = await db.conversations.find().sort("updated_at", -1).to_list(100)
    return [Conversation(**conv) for conv in conversations]

@api_router.post("/conversations", response_model=Conversation)
async def create_conversation(conv_data: ConversationCreate):
    """Create new conversation"""
    conversation_dict = conv_data.dict()
    conversation = Conversation(**conversation_dict)
    await db.conversations.insert_one(conversation.dict())
    return conversation

@api_router.get("/conversations/{conversation_id}/messages", response_model=List[Message])
async def get_messages(conversation_id: str):
    """Get messages for a conversation"""
    messages = await db.messages.find({"conversation_id": conversation_id}).sort("timestamp", 1).to_list(1000)
    return [Message(**msg) for msg in messages]

@api_router.post("/chat", response_model=Message)
async def send_message(message_data: MessageCreate):
    """Send a message and get AI response"""
    try:
        # Create conversation if none provided
        if not message_data.conversation_id:
            conversation = Conversation(title="New Chat")
            await db.conversations.insert_one(conversation.dict())
            conversation_id = conversation.id
        else:
            conversation_id = message_data.conversation_id
            # Update conversation timestamp
            await db.conversations.update_one(
                {"id": conversation_id},
                {"$set": {"updated_at": datetime.utcnow()}}
            )

        # Save user message
        user_message = Message(
            conversation_id=conversation_id,
            content=message_data.content,
            role="user",
            message_type=message_data.message_type
        )
        await db.messages.insert_one(user_message.dict())

        # Get conversation to determine persona
        conversation = await db.conversations.find_one({"id": conversation_id})
        persona_id = conversation.get("persona_id", "default") if conversation else "default"

        # Generate AI response
        ai_response_text = await get_chat_response(message_data.content, conversation_id, persona_id)
        
        # Save AI response
        ai_message = Message(
            conversation_id=conversation_id,
            content=ai_response_text,
            role="assistant",
            message_type="text"
        )
        await db.messages.insert_one(ai_message.dict())

        return ai_message

    except Exception as e:
        logger.error(f"Error in send_message: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.post("/generate-image", response_model=Message)
async def generate_image_endpoint(image_request: ImageGenerateRequest):
    """Generate an image using DALL-E"""
    try:
        # Update conversation timestamp
        await db.conversations.update_one(
            {"id": image_request.conversation_id},
            {"$set": {"updated_at": datetime.utcnow()}}
        )

        # Save user request
        user_message = Message(
            conversation_id=image_request.conversation_id,
            content=f"Generate image: {image_request.prompt}",
            role="user",
            message_type="text"
        )
        await db.messages.insert_one(user_message.dict())

        # Generate image
        image_b64 = await generate_image(image_request.prompt, image_request.conversation_id)
        
        # Save AI response with image
        ai_message = Message(
            conversation_id=image_request.conversation_id,
            content=f"Generated image for: {image_request.prompt}",
            role="assistant",
            message_type="image",
            image_data=image_b64
        )
        await db.messages.insert_one(ai_message.dict())

        return ai_message

    except Exception as e:
        logger.error(f"Error in generate_image_endpoint: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/personas", response_model=List[Persona])
async def get_personas():
    """Get all available personas"""
    personas = await db.personas.find().to_list(100)
    return [Persona(**persona) for persona in personas]

@api_router.put("/conversations/{conversation_id}/persona")
async def update_conversation_persona(conversation_id: str, persona_id: str):
    """Update conversation persona"""
    await db.conversations.update_one(
        {"id": conversation_id},
        {"$set": {"persona_id": persona_id, "updated_at": datetime.utcnow()}}
    )
    return {"success": True}

@api_router.delete("/conversations/{conversation_id}")
async def delete_conversation(conversation_id: str):
    """Delete a conversation and its messages"""
    await db.conversations.delete_one({"id": conversation_id})
    await db.messages.delete_many({"conversation_id": conversation_id})
    return {"success": True}

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()