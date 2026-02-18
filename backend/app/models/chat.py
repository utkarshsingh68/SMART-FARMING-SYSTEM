"""
Chat Models - AI Chatbot Conversation
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict
from datetime import datetime
from enum import Enum


class MessageRole(str, Enum):
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


class MessageType(str, Enum):
    TEXT = "text"
    SUGGESTION = "suggestion"
    ALERT = "alert"
    DATA = "data"
    ACTION = "action"


class ChatMessage(BaseModel):
    """Individual chat message"""
    role: MessageRole
    content: str
    message_type: MessageType = MessageType.TEXT
    
    # For data-rich responses
    data: Optional[Dict] = None
    charts: Optional[List[Dict]] = None
    actions: Optional[List[Dict]] = None  # Suggested actions user can take
    
    # Metadata
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    tokens_used: Optional[int] = None
    
    # For context retrieval
    sources: Optional[List[Dict]] = None  # Knowledge base sources used


class ChatRequest(BaseModel):
    """Chat request from user"""
    message: str = Field(..., min_length=1, max_length=4000)
    conversation_id: Optional[str] = None
    include_context: bool = True
    language: str = "en"
    
    # Optional context
    field_id: Optional[str] = None
    current_sensor_data: Optional[Dict] = None


class ChatResponse(BaseModel):
    """Chat response to user"""
    conversation_id: str
    message: ChatMessage
    
    # Follow-up suggestions
    suggested_questions: Optional[List[str]] = None
    
    # Related data
    related_predictions: Optional[List[Dict]] = None
    recommended_actions: Optional[List[Dict]] = None


class ChatHistory(BaseModel):
    """Chat conversation history"""
    id: str = Field(..., alias="_id")
    user_id: str
    conversation_id: str
    
    messages: List[ChatMessage]
    
    title: Optional[str] = None
    summary: Optional[str] = None
    
    field_id: Optional[str] = None
    topics: List[str] = Field(default_factory=list)
    
    created_at: datetime
    updated_at: datetime
    
    is_archived: bool = False
    
    class Config:
        populate_by_name = True


class KnowledgeDocument(BaseModel):
    """Agricultural knowledge base document"""
    id: str = Field(..., alias="_id")
    title: str
    content: str
    
    category: str  # "crops", "soil", "irrigation", "pests", "weather", etc.
    subcategory: Optional[str] = None
    tags: List[str] = Field(default_factory=list)
    
    # For vector search
    embedding: Optional[List[float]] = None
    
    source: Optional[str] = None
    author: Optional[str] = None
    
    is_active: bool = True
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    class Config:
        populate_by_name = True


class ChatFeedback(BaseModel):
    """User feedback on chat response"""
    conversation_id: str
    message_index: int
    
    rating: int = Field(..., ge=1, le=5)
    helpful: bool
    
    feedback_text: Optional[str] = None
    feedback_type: Optional[str] = None  # "incorrect", "incomplete", "off-topic", etc.
    
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class AgricultureContext(BaseModel):
    """Context for agricultural queries"""
    field_id: Optional[str] = None
    crop_type: Optional[str] = None
    growth_stage: Optional[str] = None
    
    current_conditions: Optional[Dict] = None
    recent_predictions: Optional[List[Dict]] = None
    weather_forecast: Optional[Dict] = None
    
    user_location: Optional[str] = None
    season: Optional[str] = None
