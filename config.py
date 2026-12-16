import os
from dotenv import load_dotenv
from langchain.chat_models import init_chat_model

load_dotenv()

base_url = os.getenv("DASHSCOPE_BASE_URL")
api_key = os.getenv("DASHSCOPE_API_KEY")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")


def get_model():
    return init_chat_model(
        model="qwen3.7-plus",
        model_provider="openai",
        base_url=base_url,
        api_key=api_key
    )
