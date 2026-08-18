import os
from dotenv import load_dotenv
from langchain_ollama.chat_models import ChatOllama
from langchain_aws import ChatBedrock


load_dotenv(override=True)

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL")
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
BEDROCK_MODEL_ID = os.getenv("BEDROCK_MODEL_ID", "anthropic.claude-3-5-sonnet-20241022-v2:0")


AGENT_MODELS = {
    "agent1": os.getenv("OLLAMA_MODEL_AGENT1"),
    "agent2": os.getenv("OLLAMA_MODEL_AGENT2"),
    "agent3": os.getenv("OLLAMA_MODEL_AGENT3"),
    "agent4": os.getenv("OLLAMA_MODEL_AGENT4"),
    "agent5": os.getenv("OLLAMA_MODEL_AGENT5"),
}

def get_model(agent_name:str, temp : float= (0.3)) -> ChatOllama:
    if agent_name not in AGENT_MODELS:
        raise ValueError(
            f"Unknown agent_name = {agent_name}. agent_name must me in this list [{list(AGENT_MODELS.keys())}]"
        )

    return ChatOllama(
        model=AGENT_MODELS[agent_name], # type: ignore
        temperature=temp,
        base_url=OLLAMA_BASE_URL,
        num_predict=2048,
        repeat_penalty=1.1
    )

def get_aws_bedrock(temp:float = (0.2)) -> ChatBedrock:
    return ChatBedrock(
        model=BEDROCK_MODEL_ID,
        region=AWS_REGION,
        model_kwargs={"tempateture":temp},
        beta_use_converse_api=True,
    )