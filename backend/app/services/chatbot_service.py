"""
AI Chatbot Service
Groq API integration with agricultural knowledge retrieval
"""

import logging
from datetime import datetime
from typing import List, Dict, Optional, Tuple
import json
import httpx

from openai import AsyncOpenAI

from app.core.config import settings
from app.models.chat import ChatMessage, MessageRole, MessageType, AgricultureContext
from app.core.database import Database

logger = logging.getLogger(__name__)


# Agricultural knowledge base for retrieval
AGRICULTURAL_KNOWLEDGE = {
    "irrigation_tips": """
    Irrigation Best Practices:
    - Water early morning or late evening to reduce evaporation
    - Use drip irrigation for water efficiency
    - Monitor soil moisture levels regularly
    - Adjust irrigation based on weather forecasts
    - Deep, infrequent watering encourages deep root growth
    - Avoid overwatering which can lead to root rot and nutrient leaching
    """,
    
    "soil_health": """
    Maintaining Soil Health:
    - Test soil pH annually (optimal range: 6.0-7.0 for most crops)
    - Add organic matter to improve soil structure
    - Practice crop rotation to prevent nutrient depletion
    - Use cover crops to prevent erosion
    - Avoid excessive tillage which can damage soil structure
    - Maintain proper drainage to prevent waterlogging
    """,
    
    "npk_guide": """
    NPK (Nitrogen-Phosphorus-Potassium) Guide:
    - Nitrogen (N): Essential for leaf growth. Deficiency shows as yellowing leaves.
    - Phosphorus (P): Important for root development and flowering. Deficiency shows as purple leaves.
    - Potassium (K): Aids disease resistance and fruit quality. Deficiency shows as brown leaf edges.
    - Optimal levels vary by crop but generally: N: 40-80 mg/kg, P: 30-60 mg/kg, K: 40-70 mg/kg
    """,
    
    "pest_management": """
    Integrated Pest Management:
    - Regular scouting for early pest detection
    - Use beneficial insects for biological control
    - Rotate pesticides to prevent resistance
    - Maintain field hygiene to reduce pest habitat
    - Use pest-resistant crop varieties when available
    - Apply pesticides at correct timing and dosage
    """,
    
    "crop_diseases": """
    Common Crop Disease Management:
    - Fungal diseases: Ensure good air circulation, avoid overhead watering
    - Bacterial diseases: Remove and destroy infected plants, use clean tools
    - Viral diseases: Control insect vectors, use certified disease-free seeds
    - Root rot: Improve drainage, avoid overwatering
    - Apply appropriate fungicides preventively during high-risk periods
    """,
    
    "weather_adaptation": """
    Weather Adaptation Strategies:
    - Frost: Use mulch, row covers, or irrigation for protection
    - Drought: Use mulch, drought-tolerant varieties, efficient irrigation
    - Heavy rain: Ensure drainage, stake plants, apply fungicides preventively
    - Heat stress: Provide shade, increase irrigation, mulch heavily
    - Wind: Use windbreaks, stake tall plants, delay spraying
    """,
    
    "seasonal_planning": """
    Seasonal Farm Planning:
    - Spring: Soil preparation, planting summer crops, apply base fertilizers
    - Summer: Irrigation management, pest monitoring, mid-season fertilization
    - Autumn: Harvest timing, soil testing, plant cover crops
    - Winter: Equipment maintenance, planning next season, soil amendments
    """
}


class ChatbotService:
    """AI Chatbot service with agricultural expertise using Groq API"""
    
    def __init__(self):
        self.client = None
        # Use Groq API (OpenAI-compatible)
        if settings.GROQ_API_KEY:
            self.client = AsyncOpenAI(
                api_key=settings.GROQ_API_KEY,
                base_url="https://api.groq.com/openai/v1",
                http_client=httpx.AsyncClient(verify=False)
            )
            self.model = settings.GROQ_MODEL
            logger.info(f"Chatbot initialized with Groq API, model: {self.model}")
        elif settings.OPENAI_API_KEY:
            self.client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
            self.model = settings.OPENAI_MODEL
            logger.info(f"Chatbot initialized with OpenAI API, model: {self.model}")
        else:
            self.model = "fallback"
            logger.warning("No API key configured, using fallback responses")
    
    async def get_response(
        self,
        message: str,
        context: AgricultureContext,
        history: Optional[List[Dict]] = None,
        include_context: bool = True,
        language: str = "en"
    ) -> Tuple[ChatMessage, List[str]]:
        """Generate AI response with agricultural context"""
        
        # Build system prompt
        system_prompt = self._build_system_prompt(context, language)
        
        # Retrieve relevant knowledge
        relevant_knowledge = self._retrieve_knowledge(message)
        
        # Build messages for OpenAI
        messages = [{"role": "system", "content": system_prompt}]
        
        # Add relevant knowledge
        if relevant_knowledge:
            messages.append({
                "role": "system",
                "content": f"Relevant agricultural knowledge:\n{relevant_knowledge}"
            })
        
        # Add context data if available
        if include_context and context.current_conditions:
            context_str = self._format_context(context)
            messages.append({
                "role": "system",
                "content": f"Current farm conditions:\n{context_str}"
            })
        
        # Add conversation history
        if history:
            for msg in history[-10:]:  # Last 10 messages
                messages.append({
                    "role": msg["role"],
                    "content": msg["content"]
                })
        
        # Add user message
        messages.append({"role": "user", "content": message})
        
        # Generate response
        if self.client:
            try:
                response = await self._call_openai(messages)
            except Exception as e:
                logger.error(f"OpenAI API error: {e}")
                response = self._fallback_response(message, context)
        else:
            response = self._fallback_response(message, context)
        
        # Generate suggested follow-up questions
        suggested_questions = self._generate_suggestions(message, context)
        
        # Create response message
        response_message = ChatMessage(
            role=MessageRole.ASSISTANT,
            content=response,
            message_type=MessageType.TEXT,
            timestamp=datetime.utcnow(),
            sources=[{"type": "knowledge_base"}] if relevant_knowledge else None
        )
        
        return response_message, suggested_questions
    
    def _build_system_prompt(self, context: AgricultureContext, language: str) -> str:
        """Build system prompt for the AI"""
        prompt = """You are an expert agricultural advisor AI assistant for a smart farming system. 
Your role is to provide helpful, accurate, and practical farming advice based on:
- Real-time sensor data from the farm
- Agricultural best practices
- Local conditions and crop requirements

Guidelines:
- Be concise but thorough in your responses
- Provide actionable recommendations
- Explain the reasoning behind your advice
- Consider the current conditions when giving advice
- If you're unsure about something, say so
- Suggest when professional consultation might be needed

Topics you can help with:
- Irrigation timing and water management
- Soil health and fertility
- Crop selection and rotation
- Pest and disease management
- Weather adaptation strategies
- Fertilizer application
- Yield optimization"""
        
        if context.crop_type:
            prompt += f"\n\nCurrent crop: {context.crop_type}"
        if context.growth_stage:
            prompt += f"\nGrowth stage: {context.growth_stage}"
        if context.season:
            prompt += f"\nSeason: {context.season}"
        
        if language != "en":
            prompt += f"\n\nPlease respond in {language}."
        
        return prompt
    
    def _retrieve_knowledge(self, message: str) -> str:
        """Retrieve relevant knowledge based on the message"""
        message_lower = message.lower()
        relevant_sections = []
        
        # Keyword matching for retrieval
        if any(word in message_lower for word in ['water', 'irrigat', 'moisture', 'dry']):
            relevant_sections.append(AGRICULTURAL_KNOWLEDGE['irrigation_tips'])
        
        if any(word in message_lower for word in ['soil', 'ph', 'health', 'quality']):
            relevant_sections.append(AGRICULTURAL_KNOWLEDGE['soil_health'])
        
        if any(word in message_lower for word in ['fertilizer', 'npk', 'nitrogen', 'phosphorus', 'potassium', 'nutrient']):
            relevant_sections.append(AGRICULTURAL_KNOWLEDGE['npk_guide'])
        
        if any(word in message_lower for word in ['pest', 'insect', 'bug', 'worm']):
            relevant_sections.append(AGRICULTURAL_KNOWLEDGE['pest_management'])
        
        if any(word in message_lower for word in ['disease', 'fungus', 'rot', 'wilt', 'blight']):
            relevant_sections.append(AGRICULTURAL_KNOWLEDGE['crop_diseases'])
        
        if any(word in message_lower for word in ['weather', 'rain', 'frost', 'heat', 'drought', 'wind']):
            relevant_sections.append(AGRICULTURAL_KNOWLEDGE['weather_adaptation'])
        
        if any(word in message_lower for word in ['season', 'spring', 'summer', 'winter', 'autumn', 'plan']):
            relevant_sections.append(AGRICULTURAL_KNOWLEDGE['seasonal_planning'])
        
        return "\n\n".join(relevant_sections[:2])  # Limit to 2 sections
    
    def _format_context(self, context: AgricultureContext) -> str:
        """Format context data for the AI"""
        lines = []
        
        if context.current_conditions:
            cond = context.current_conditions
            if cond.get('soil_moisture') is not None:
                lines.append(f"- Soil moisture: {cond['soil_moisture']}%")
            if cond.get('temperature') is not None:
                lines.append(f"- Temperature: {cond['temperature']}°C")
            if cond.get('humidity') is not None:
                lines.append(f"- Humidity: {cond['humidity']}%")
            if cond.get('ph') is not None:
                lines.append(f"- Soil pH: {cond['ph']}")
            if cond.get('nitrogen') is not None:
                lines.append(f"- Nitrogen: {cond['nitrogen']} mg/kg")
            if cond.get('phosphorus') is not None:
                lines.append(f"- Phosphorus: {cond['phosphorus']} mg/kg")
            if cond.get('potassium') is not None:
                lines.append(f"- Potassium: {cond['potassium']} mg/kg")
        
        if context.recent_predictions:
            lines.append("\nRecent predictions:")
            for pred in context.recent_predictions[:3]:
                lines.append(f"- {pred['type']}: {json.dumps(pred['result'])[:100]}")
        
        return "\n".join(lines)
    
    async def _call_openai(self, messages: List[Dict]) -> str:
        """Call OpenAI API"""
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=0.7,
            max_tokens=1000
        )
        
        return response.choices[0].message.content
    
    def _fallback_response(self, message: str, context: AgricultureContext) -> str:
        """Generate fallback response when OpenAI is unavailable"""
        message_lower = message.lower()
        
        # Check for common queries and provide canned responses
        if any(word in message_lower for word in ['irrigat', 'water']):
            if context.current_conditions and context.current_conditions.get('soil_moisture'):
                moisture = context.current_conditions['soil_moisture']
                if moisture < 30:
                    return f"Based on your current soil moisture level of {moisture}%, I recommend irrigating soon. Your soil is quite dry. Water deeply in the early morning for best results."
                elif moisture < 50:
                    return f"Your soil moisture is at {moisture}%, which is moderate. Consider light irrigation within the next day or two, especially if temperatures are high."
                else:
                    return f"Your soil moisture is at {moisture}%, which is adequate. No immediate irrigation needed unless you observe plant stress."
            return "To provide specific irrigation advice, I need soil moisture data. Generally, irrigate when soil moisture drops below 40% and water deeply rather than frequently."
        
        if any(word in message_lower for word in ['fertilizer', 'npk']):
            return AGRICULTURAL_KNOWLEDGE['npk_guide']
        
        if any(word in message_lower for word in ['soil', 'health']):
            return AGRICULTURAL_KNOWLEDGE['soil_health']
        
        if any(word in message_lower for word in ['pest', 'insect']):
            return AGRICULTURAL_KNOWLEDGE['pest_management']
        
        if any(word in message_lower for word in ['hello', 'hi', 'help']):
            return """Hello! I'm your Smart Farming Assistant. I can help you with:
- Irrigation timing and water management
- Soil health assessment and improvement
- Fertilizer recommendations
- Crop selection and recommendations
- Pest and disease management
- Weather adaptation strategies

What would you like to know about?"""
        
        return "I'm here to help with your farming questions. Could you please be more specific about what you'd like to know? I can assist with irrigation, soil health, fertilizers, pest management, and more."
    
    def _generate_suggestions(self, message: str, context: AgricultureContext) -> List[str]:
        """Generate suggested follow-up questions"""
        suggestions = []
        message_lower = message.lower()
        
        if 'irrigation' in message_lower or 'water' in message_lower:
            suggestions = [
                "How can I improve water efficiency?",
                "What's the best time to irrigate?",
                "How do I know if I'm overwatering?"
            ]
        elif 'soil' in message_lower:
            suggestions = [
                "How can I improve soil health?",
                "What does my pH level mean?",
                "Should I add organic matter?"
            ]
        elif 'fertilizer' in message_lower:
            suggestions = [
                "When should I apply fertilizer?",
                "How much fertilizer do I need?",
                "What's causing the nutrient deficiency?"
            ]
        else:
            suggestions = [
                "What's my soil health status?",
                "Should I irrigate now?",
                "What fertilizer do I need?",
                "What crops are best for my field?"
            ]
        
        return suggestions
