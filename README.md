# WeatherBot

WeatherBot is a simple AI-powered web app that answers everyday weather questions in plain English.  
It uses OpenAI’s GPT model to understand what city you’re asking about and then pulls live weather data from OpenWeatherMap.

---

## Overview
The project is built with FastAPI and uses LangGraph to organize the logic into two main parts:
- **Agent Node:** Uses GPT-3.5 to figure out which city the user mentioned.
- **Weather Node:** Gets the current weather for that city using the OpenWeatherMap API and turns it into an easy-to-read response.

The app includes a small built-in web interface (HTML and JavaScript) where you can type something like  
*“What’s the weather in Tokyo right now?”* and get an instant, clear answer.

---

## Key Features
- Understands natural language weather questions  
- Uses GPT to identify the city name from your query  
- Fetches real-time weather data from OpenWeatherMap  
- Returns short, readable summaries instead of raw data  
- Comes with a simple local UI for quick interaction  

---

## Technologies Used
- Python  
- FastAPI  
- LangGraph  
- OpenAI API (GPT-3.5 Turbo)  
- OpenWeatherMap API  
- Uvicorn  
- HTML, CSS, JavaScript
