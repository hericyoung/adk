'''
Description: file content
Author: Heric Young
Date: 2025-11-30 01:56:15
LastEditors: Heric Young
LastEditTime: 2025-11-30 13:17:26
'''
import vertexai
from . import agent # modify this if your agent is not in agent.py


PROJECT_ID = "gen-lang-client-0036960077"
LOCATION = "us-central1"
STAGING_BUCKET = "gs://kaggle_4_hericyoung"

# Initialize the Vertex AI SDK
vertexai.init(
    project=PROJECT_ID,
    location=LOCATION,
    staging_bucket=STAGING_BUCKET,
)


from vertexai import agent_engines

# Wrap the agent in an AdkApp object
app = agent_engines.AdkApp(
    agent=agent.root_agent,
    enable_tracing=True,
)

remote_app = agent_engines.create(
    agent_engine=app,
    requirements=[
        "google-cloud-aiplatform[adk,agent_engines]"   
    ]
)

print(f"Deployment finished!")
print(f"Resource Name: {remote_app.resource_name}")
# Resource Name: "projects/{PROJECT_NUMBER}/locations/{LOCATION}/reasoningEngines/{RESOURCE_ID}"
#       Note: The PROJECT_NUMBER is different than the PROJECT_ID.