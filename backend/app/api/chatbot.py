"""
AI Chatbot API Endpoints
Agricultural knowledge retrieval and AI-powered advice
"""

from fastapi import APIRouter, Depends, HTTPException, status
from datetime import datetime
from typing import List, Optional
import uuid
import logging

from app.core.database import get_database
from app.core.security import get_current_user
from app.models.user import UserInDB
from app.models.chat import (
    ChatRequest, ChatResponse, ChatMessage, ChatHistory,
    ChatFeedback, MessageRole, MessageType, AgricultureContext
)
from app.services.chatbot_service import ChatbotService

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/message", response_model=ChatResponse)
async def send_message(
    request: ChatRequest,
    current_user: UserInDB = Depends(get_current_user),
    db=Depends(get_database)
):
    """Send a message to the AI chatbot"""
    # Get or create conversation
    conversation_id = request.conversation_id or str(uuid.uuid4())
    
    # Get conversation history
    history = None
    if request.conversation_id:
        history = await db.chat_history.find_one({
            "conversation_id": request.conversation_id,
            "user_id": current_user.id
        })
    
    # Build context
    context = AgricultureContext(
        field_id=request.field_id,
        user_location=current_user.location
    )
    
    # Add sensor data context if field specified
    if request.field_id:
        sensor_data = await db.sensor_readings.find_one(
            {"field_id": request.field_id},
            sort=[("timestamp", -1)]
        )
        if sensor_data:
            context.current_conditions = {
                "soil_moisture": sensor_data.get("soil_moisture"),
                "temperature": sensor_data.get("temperature"),
                "humidity": sensor_data.get("humidity"),
                "ph": sensor_data.get("ph"),
                "nitrogen": sensor_data.get("nitrogen"),
                "phosphorus": sensor_data.get("phosphorus"),
                "potassium": sensor_data.get("potassium")
            }
        
        # Add recent predictions
        recent_preds = await db.predictions.find(
            {"field_id": request.field_id}
        ).sort("timestamp", -1).limit(5).to_list(length=5)
        
        if recent_preds:
            context.recent_predictions = [
                {"type": p["prediction_type"], "result": p["result"]}
                for p in recent_preds
            ]
    
    # Get chatbot response
    chatbot_service = ChatbotService()
    response_message, suggested_questions = await chatbot_service.get_response(
        message=request.message,
        context=context,
        history=history["messages"] if history else None,
        include_context=request.include_context,
        language=request.language
    )
    
    # Create user message object
    user_message = ChatMessage(
        role=MessageRole.USER,
        content=request.message,
        timestamp=datetime.utcnow()
    )
    
    # Save to history
    if history:
        # Update existing conversation
        await db.chat_history.update_one(
            {"conversation_id": conversation_id},
            {
                "$push": {
                    "messages": {
                        "$each": [user_message.model_dump(), response_message.model_dump()]
                    }
                },
                "$set": {"updated_at": datetime.utcnow()}
            }
        )
    else:
        # Create new conversation
        new_history = {
            "_id": str(uuid.uuid4()),
            "user_id": current_user.id,
            "conversation_id": conversation_id,
            "messages": [user_message.model_dump(), response_message.model_dump()],
            "field_id": request.field_id,
            "topics": [],
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
            "is_archived": False
        }
        await db.chat_history.insert_one(new_history)
    
    return ChatResponse(
        conversation_id=conversation_id,
        message=response_message,
        suggested_questions=suggested_questions
    )


@router.get("/history", response_model=List[ChatHistory])
async def get_chat_history(
    limit: int = 20,
    include_archived: bool = False,
    current_user: UserInDB = Depends(get_current_user),
    db=Depends(get_database)
):
    """Get user's chat conversation history"""
    query = {"user_id": current_user.id}
    if not include_archived:
        query["is_archived"] = False
    
    cursor = db.chat_history.find(query).sort("updated_at", -1).limit(limit)
    histories = await cursor.to_list(length=limit)
    
    return [ChatHistory(**h) for h in histories]


@router.get("/history/{conversation_id}", response_model=ChatHistory)
async def get_conversation(
    conversation_id: str,
    current_user: UserInDB = Depends(get_current_user),
    db=Depends(get_database)
):
    """Get a specific conversation"""
    history = await db.chat_history.find_one({
        "conversation_id": conversation_id,
        "user_id": current_user.id
    })
    
    if not history:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found"
        )
    
    return ChatHistory(**history)


@router.delete("/history/{conversation_id}")
async def delete_conversation(
    conversation_id: str,
    current_user: UserInDB = Depends(get_current_user),
    db=Depends(get_database)
):
    """Delete a conversation"""
    result = await db.chat_history.delete_one({
        "conversation_id": conversation_id,
        "user_id": current_user.id
    })
    
    if result.deleted_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found"
        )
    
    return {"status": "deleted"}


@router.put("/history/{conversation_id}/archive")
async def archive_conversation(
    conversation_id: str,
    current_user: UserInDB = Depends(get_current_user),
    db=Depends(get_database)
):
    """Archive a conversation"""
    result = await db.chat_history.update_one(
        {"conversation_id": conversation_id, "user_id": current_user.id},
        {"$set": {"is_archived": True}}
    )
    
    if result.modified_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found"
        )
    
    return {"status": "archived"}


@router.post("/feedback")
async def submit_feedback(
    feedback: ChatFeedback,
    current_user: UserInDB = Depends(get_current_user),
    db=Depends(get_database)
):
    """Submit feedback on a chat response"""
    feedback_dict = feedback.model_dump()
    feedback_dict["user_id"] = current_user.id
    
    await db.chat_feedback.insert_one(feedback_dict)
    
    return {"status": "feedback_recorded"}


@router.get("/suggestions")
async def get_suggested_topics(
    field_id: Optional[str] = None,
    current_user: UserInDB = Depends(get_current_user),
    db=Depends(get_database)
):
    """Get suggested questions based on current farm status"""
    suggestions = [
        "What's the current health status of my soil?",
        "When should I irrigate my crops next?",
        "What fertilizer do I need to apply?",
        "What crops are best suited for my field?",
        "How can I improve my crop yield?",
        "What are the signs of nutrient deficiency?"
    ]
    
    # Add context-specific suggestions if field data available
    if field_id:
        sensor_data = await db.sensor_readings.find_one(
            {"field_id": field_id},
            sort=[("timestamp", -1)]
        )
        
        if sensor_data:
            moisture = sensor_data.get("soil_moisture", 50)
            if moisture < 30:
                suggestions.insert(0, "My soil seems dry - should I water now?")
            elif moisture > 80:
                suggestions.insert(0, "Is my soil too wet? What should I do?")
            
            ph = sensor_data.get("ph", 7)
            if ph and (ph < 5.5 or ph > 8):
                suggestions.insert(0, f"My soil pH is {ph} - how can I adjust it?")
    
    return {"suggestions": suggestions[:8]}
