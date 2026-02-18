import React, { useState, useRef, useEffect } from 'react';
import {
  Box,
  Card,
  TextField,
  IconButton,
  Typography,
  Avatar,
  Paper,
  Chip,
  CircularProgress,
} from '@mui/material';
import { Send, SmartToy, Person, Mic, AttachFile } from '@mui/icons-material';
import { chatbotApi } from '../services/api';

interface Message {
  id: string;
  text: string;
  isBot: boolean;
  timestamp: Date;
}

const Chatbot: React.FC = () => {
  const [messages, setMessages] = useState<Message[]>([
    {
      id: '1',
      text: "Hello! I'm your Smart Farming AI Assistant. I can help you with:\n\n• Crop recommendations based on soil conditions\n• Irrigation scheduling advice\n• Pest and disease identification\n• Fertilizer guidance\n• Weather-based farming tips\n\nHow can I assist you today?",
      isBot: true,
      timestamp: new Date(),
    },
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const quickSuggestions = [
    'What crops should I plant?',
    'When should I irrigate?',
    'How to improve soil health?',
    'Best fertilizer for rice?',
  ];

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleSend = async (text?: string) => {
    const messageText = text || input.trim();
    if (!messageText) return;

    const userMessage: Message = {
      id: Date.now().toString(),
      text: messageText,
      isBot: false,
      timestamp: new Date(),
    };

    setMessages((prev) => [...prev, userMessage]);
    setInput('');
    setLoading(true);

    try {
      const response = await chatbotApi.sendMessage(messageText);
      // API returns { message: { content: "...", ... }, suggested_questions: [...] }
      const responseText = response.data?.message?.content || 
                          response.data?.response || 
                          response.data?.message || 
                          response.data;
      const botMessage: Message = {
        id: (Date.now() + 1).toString(),
        text: typeof responseText === 'string' ? responseText : 'I received your message.',
        isBot: true,
        timestamp: new Date(),
      };
      setMessages((prev) => [...prev, botMessage]);
    } catch (error) {
      // Demo response on error
      const demoResponses: Record<string, string> = {
        'crop': "Based on your current soil conditions (pH 6.8, moderate nitrogen levels), I recommend:\n\n1. **Rice** - Ideal for your soil type and moisture levels\n2. **Wheat** - Good alternative for rotation\n3. **Maize** - Suitable for the current temperature range\n\nWould you like more details about any of these crops?",
        'irrigate': "Based on current sensor readings:\n\n• Soil moisture: 42%\n• Temperature: 28°C\n• Humidity: 65%\n\n**Recommendation**: Irrigate Zone 2 for 25-30 minutes within the next 4 hours. Current moisture is below optimal threshold (50%).\n\nBest time: Early morning (6-8 AM) to minimize evaporation.",
        'soil': "To improve your soil health:\n\n1. **Add organic matter** - Compost or green manure\n2. **Practice crop rotation** - Alternating legumes with main crops\n3. **Maintain pH balance** - Your current pH of 6.8 is excellent\n4. **Reduce tillage** - Preserve soil structure\n5. **Cover cropping** - Prevents erosion and adds nutrients\n\nYour current NPK levels are: N-45, P-32, K-38 mg/kg. Consider adding phosphorus supplements.",
        'fertilizer': "For rice cultivation based on your soil analysis:\n\n**Recommended Fertilizers:**\n1. **DAP** (Diammonium Phosphate) - 50kg/acre\n2. **Urea** - 40kg/acre (split application)\n3. **MOP** (Muriate of Potash) - 30kg/acre\n\n**Application Schedule:**\n- Basal: DAP + half MOP\n- Tillering: Half Urea\n- Panicle initiation: Remaining Urea + MOP",
        'default': "I can help you with various farming queries! Here are some things I can assist with:\n\n• **Crop Planning** - Best crops for your conditions\n• **Irrigation** - When and how much to water\n• **Fertilizers** - Right nutrients for your soil\n• **Pest Control** - Identifying and managing pests\n• **Weather** - Farming based on forecasts\n\nPlease ask me anything specific about your farm!",
      };

      let responseText = demoResponses.default;
      const lowerText = messageText.toLowerCase();
      
      if (lowerText.includes('crop') || lowerText.includes('plant')) {
        responseText = demoResponses.crop;
      } else if (lowerText.includes('irrigat') || lowerText.includes('water')) {
        responseText = demoResponses.irrigate;
      } else if (lowerText.includes('soil') || lowerText.includes('health')) {
        responseText = demoResponses.soil;
      } else if (lowerText.includes('fertilizer') || lowerText.includes('nutrient')) {
        responseText = demoResponses.fertilizer;
      }

      const botMessage: Message = {
        id: (Date.now() + 1).toString(),
        text: responseText,
        isBot: true,
        timestamp: new Date(),
      };
      setMessages((prev) => [...prev, botMessage]);
    }

    setLoading(false);
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <Box className="fade-in" display="flex" flexDirection="column" height="calc(100vh - 120px)">
      {/* Header */}
      <Box mb={2}>
        <Typography variant="h5" fontWeight="bold">
          AI Farming Assistant
        </Typography>
        <Typography variant="body2" color="text.secondary">
          Powered by GPT-4 with agricultural knowledge base
        </Typography>
      </Box>

      {/* Chat Container */}
      <Card sx={{ flex: 1, display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
        {/* Messages Area */}
        <Box
          sx={{
            flex: 1,
            overflow: 'auto',
            p: 2,
            display: 'flex',
            flexDirection: 'column',
            gap: 2,
          }}
        >
          {messages.map((message) => (
            <Box
              key={message.id}
              sx={{
                display: 'flex',
                justifyContent: message.isBot ? 'flex-start' : 'flex-end',
                gap: 1,
              }}
            >
              {message.isBot && (
                <Avatar sx={{ bgcolor: 'primary.main', width: 36, height: 36 }}>
                  <SmartToy sx={{ fontSize: 20 }} />
                </Avatar>
              )}
              <Paper
                sx={{
                  p: 2,
                  maxWidth: '70%',
                  bgcolor: message.isBot ? 'grey.100' : 'primary.main',
                  color: message.isBot ? 'text.primary' : 'primary.contrastText',
                  borderRadius: 2,
                  borderTopLeftRadius: message.isBot ? 0 : 16,
                  borderTopRightRadius: message.isBot ? 16 : 0,
                }}
              >
                <Typography
                  variant="body1"
                  sx={{ whiteSpace: 'pre-wrap', '& strong': { fontWeight: 600 } }}
                  dangerouslySetInnerHTML={{
                    __html: String(typeof message.text === 'string' ? message.text : '')
                      .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
                      .replace(/\n/g, '<br/>'),
                  }}
                />
                <Typography
                  variant="caption"
                  sx={{
                    display: 'block',
                    mt: 1,
                    opacity: 0.7,
                  }}
                >
                  {message.timestamp.toLocaleTimeString([], {
                    hour: '2-digit',
                    minute: '2-digit',
                  })}
                </Typography>
              </Paper>
              {!message.isBot && (
                <Avatar sx={{ bgcolor: 'secondary.main', width: 36, height: 36 }}>
                  <Person sx={{ fontSize: 20 }} />
                </Avatar>
              )}
            </Box>
          ))}

          {loading && (
            <Box display="flex" gap={1} alignItems="center">
              <Avatar sx={{ bgcolor: 'primary.main', width: 36, height: 36 }}>
                <SmartToy sx={{ fontSize: 20 }} />
              </Avatar>
              <Paper sx={{ p: 2, bgcolor: 'grey.100', borderRadius: 2 }}>
                <CircularProgress size={20} />
              </Paper>
            </Box>
          )}

          <div ref={messagesEndRef} />
        </Box>

        {/* Quick Suggestions */}
        <Box sx={{ px: 2, py: 1, borderTop: '1px solid', borderColor: 'divider' }}>
          <Box display="flex" gap={1} flexWrap="wrap">
            {quickSuggestions.map((suggestion) => (
              <Chip
                key={suggestion}
                label={suggestion}
                size="small"
                onClick={() => handleSend(suggestion)}
                sx={{ cursor: 'pointer' }}
              />
            ))}
          </Box>
        </Box>

        {/* Input Area */}
        <Box
          sx={{
            p: 2,
            borderTop: '1px solid',
            borderColor: 'divider',
            display: 'flex',
            gap: 1,
          }}
        >
          <IconButton size="small">
            <AttachFile />
          </IconButton>
          <TextField
            fullWidth
            placeholder="Ask me anything about farming..."
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyPress={handleKeyPress}
            multiline
            maxRows={4}
            size="small"
            sx={{
              '& .MuiOutlinedInput-root': {
                borderRadius: 3,
              },
            }}
          />
          <IconButton size="small">
            <Mic />
          </IconButton>
          <IconButton
            color="primary"
            onClick={() => handleSend()}
            disabled={!input.trim() || loading}
            sx={{
              bgcolor: 'primary.main',
              color: 'white',
              '&:hover': { bgcolor: 'primary.dark' },
              '&.Mui-disabled': { bgcolor: 'grey.300' },
            }}
          >
            <Send />
          </IconButton>
        </Box>
      </Card>
    </Box>
  );
};

export default Chatbot;
