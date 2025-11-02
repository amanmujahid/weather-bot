from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel
from dotenv import load_dotenv
import os, uuid, json, asyncio
from langchain_openai import ChatOpenAI
from langchain_core.messages import AIMessage, HumanMessage
from langchain_community.utilities import OpenWeatherMapAPIWrapper
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph.message import add_messages
from typing_extensions import TypedDict
from typing import Annotated

load_dotenv()
openai_api_key = os.getenv("OPENAI_API_KEY")
open_weather_api_key = os.getenv("OPENWEATHERMAP_API_KEY")

app = FastAPI(title="WeatherBot")
llm = ChatOpenAI(model="gpt-3.5-turbo", temperature=0.5, openai_api_key=openai_api_key)
weather = OpenWeatherMapAPIWrapper(openweathermap_api_key=open_weather_api_key)

class State(TypedDict):
    messages: Annotated[list, add_messages]
    city: str

def agent(state: State):
    user_input = state["messages"][-1].content
    res = llm.invoke([
        HumanMessage(content=f"""You are given a question and must extract the city name from it. 
        Respond ONLY with the city name. If no city is found, respond with an empty string. 
        Question: {user_input}""")
    ])
    city_name = res.content.strip()
    if not city_name:
        return {"messages": [AIMessage(content="I couldn't find a city name in your question.")]}
    return {"messages": [AIMessage(content=f"Extracted city: {city_name}")], "city": city_name}

def weather_tool(state: State):
    city_name = state.get("city", "").strip()
    if not city_name:
        return {"messages": [AIMessage(content="No city name provided. Cannot fetch weather.")]}
    weather_info = weather.run(city_name)
    return {"messages": [AIMessage(content=weather_info)]}

memory = MemorySaver()
workflow = StateGraph(State)
workflow.add_node("agent", agent)
workflow.add_node("weather", weather_tool)
workflow.add_edge(START, "agent")
workflow.add_edge("agent", "weather")
workflow.add_edge("weather", END)
graph_app = workflow.compile(checkpointer=memory)

class AskRequest(BaseModel):
    question: str
    stream: bool = False

@app.post("/ask")
async def ask(req: AskRequest):
    question = req.question
    stream = req.stream
    if not question:
        return JSONResponse(content={"error": "No question provided"}, status_code=400)
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}
    result = graph_app.invoke({"messages": [HumanMessage(content=question)]}, config=config)
    final_response = result["messages"][-1].content
    if stream:
        async def event_stream():
            for chunk in final_response:
                yield f"data: {json.dumps({'choices': [{'delta': {'content': chunk}}]})}\n\n"
                await asyncio.sleep(0.15)
            yield "data: [DONE]\n\n"
        return StreamingResponse(event_stream(), media_type="text/event-stream")
    else:
        return JSONResponse(content={"response": final_response})



from fastapi.responses import HTMLResponse

@app.get("/", response_class=HTMLResponse)
def home():
    return """
<!doctype html>
<html>
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>WeatherBot</title>
<style>
  body { font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif; max-width: 720px; margin: 40px auto; padding: 0 16px; }
  h1 { margin: 0 0 12px; }
  form { display: flex; gap: 8px; margin-bottom: 14px; }
  input[type=text]{ flex:1; padding:10px; border:1px solid #ddd; border-radius:10px; }
  button { padding:10px 14px; border:0; background:#111; color:#fff; border-radius:10px; cursor:pointer; }
  .card { border:1px solid #eee; border-radius:14px; padding:16px; box-shadow: 0 4px 16px rgba(0,0,0,.06); }
  .muted { color:#666; font-size: 13px; }
  .row { display:flex; gap:16px; flex-wrap:wrap; }
  .pill { background:#f5f5f5; padding:6px 10px; border-radius:999px; }
  #error { color:#b00020; margin:10px 0; }
</style>
</head>
<body>
  <h1>WeatherBot</h1>
  <p class="muted">Ask for current weather (e.g., “What’s the weather in Tokyo right now?”)</p>
  <form id="f">
    <input id="q" type="text" placeholder="Type your question…" required />
    <button>Ask</button>
  </form>
  <div id="error"></div>
  <div id="result" class="card" style="display:none">
    <div id="summary" style="margin-bottom:10px; font-size:16px;"></div>
  </div>

<script>
const f = document.getElementById("f");
const q = document.getElementById("q");
const err = document.getElementById("error");
const card = document.getElementById("result");
const summary = document.getElementById("summary");

f.addEventListener("submit", async (e)=>{
  e.preventDefault();
  err.textContent = "";
  card.style.display = "none";
  const body = { question: q.value, stream: false };
  try{
    const res = await fetch("/ask", {
      method:"POST",
      headers: { "Content-Type":"application/json" },
      body: JSON.stringify(body)
    });
    const data = await res.json();
    summary.textContent = data.response || "No response received.";
    card.style.display = "block";
  }catch(e){
    err.textContent = "Request failed: " + e;
  }
});
</script>
</body>
</html>
    """
