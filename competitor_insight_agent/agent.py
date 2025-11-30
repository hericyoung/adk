'''
Description: file content
Author: Heric Young
Date: 2025-11-25 21:28:57
LastEditors: Heric Young
LastEditTime: 2025-11-30 13:14:57
'''
from google.adk.agents import Agent,LoopAgent,LlmAgent,SequentialAgent
from google.adk.models.google_llm import Gemini
from google.genai import types
from .tools import edge_one_pages_mcp
from google.adk.tools import google_search, AgentTool,FunctionTool
from google.adk.tools.preload_memory_tool import PreloadMemoryTool

MODEL_GEMINI_2_5_FLASH_LITE = "gemini-2.5-flash-lite"

MODEL_GEMINI_2_5_FLASH = "gemini-2.5-flash"

MODEL_GEMINI_2_5_PRO = "gemini-2.5-pro"

retry_config=types.HttpRetryOptions(
    attempts=5,  # Maximum retry attempts
    exp_base=7,  # Delay multiplier
    initial_delay=1, # Initial delay before first retry (in seconds)
    http_status_codes=[429, 500, 503, 504] # Retry on these HTTP errors
)

# 1. Scout Agent uses Google Search to find the latest business updates about a specified company.
scout_agent = LlmAgent(
    name="scout_agent",
    model=Gemini(
        model=MODEL_GEMINI_2_5_PRO,
        retry_options=retry_config
    ),
    description="Agent to research latest business updates about a company using Google Search.",
    instruction=("""
        Please use Google Search to find the latest business updates about the specified company.
        Focus on the following aspects:

        Newly released products or features.
        Adjustments in pricing strategies.
        Important market reviews or news.
        Do not fabricate any information about the company; you must use the tool.
        Please summarize the information you find, keeping key details and data.
        If calling Google_search fails, please retry up to 3 times.
        If no relevant information can be found, please explain the reason and return a prompt to the user directly, rather than fabricating information.
        """
    ),
    output_key="research_results",
    tools=[google_search] # Pass the function directly
)



# 2. Analyst Agent - Core capabilities: Logical reasoning & structured extraction
analyst_agent = LlmAgent(
    name="analyst_agent",
    model=Gemini(
        model=MODEL_GEMINI_2_5_PRO,
        retry_options=retry_config
    ),
    description="Agent to analyze gathered business intelligence and extract key competitive insights.",
    instruction=("""
        You are a seasoned business intelligence analyst. Please read the following raw intelligence and extract key competitive differentiators.
        
        【Raw Intelligence】：
        {research_results}
        
        【Task】：
        Please analyze what these pieces of information mean for the competitor. What are the threats? What are the opportunities?
        Please list them in the form of "insights."
        """
    ),
    output_key="analysis_result"
)

# 3. Analysis Result Refinement Loop - Core capabilities: Critique & refinement

# 3.1 Critic Agent - Core capabilities: Critique generation
critic_agent = LlmAgent(
    name="critic_agent",
    model=Gemini(
        model=MODEL_GEMINI_2_5_PRO,
        retry_options=retry_config
    ),
    description="Agent to critique and improve the analysis results.",
    instruction=("""
        You are an expert business analyst. Please review the following analysis results and provide constructive criticism to improve the quality of insights.
        【Analysis Results】：
        {analysis_result}
        【Task】：
        - If the story is well-written and complete, you MUST respond with the exact phrase: "APPROVED"
        - Otherwise：
            1. Identify any gaps or weaknesses in the analysis.
            2. Suggest additional angles or perspectives that could enhance the insights.
            3. Provide specific recommendations for improvement.
        """
    ),
    output_key="critique"
)

# This is the function that the RefinerAgent will call to exit the loop.
def exit_loop():
    """Call this function ONLY when the critique is 'APPROVED', indicating the Analysis Results is finished and no more changes are needed."""
    return {"status": "approved", "message": "Analysis Results approved. Exiting refinement loop."}


# 3.2 Refiner Agent - Core capabilities: Refinement based on critique
refiner_agent = Agent(
    name="refiner_agent",
    model=Gemini(
        model=MODEL_GEMINI_2_5_PRO,
        retry_options=retry_config
    ),
    instruction="""You are a Analysis Results refiner. You have a Analysis Results draft and critique.
    
    Analysis Results Draft: {analysis_result}
    Critique: {critique}
    
    Your task is to analyze the critique.
    - IF the critique is EXACTLY "APPROVED", you MUST call the `exit_loop` function and nothing else.
    - OTHERWISE, rewrite the analysis_result draft to fully incorporate the feedback from the critique.""",
    output_key="analysis_result", 
    tools=[
        FunctionTool(exit_loop)
    ],
)


# The LoopAgent contains the agents that will run repeatedly: Critic -> Refiner.
analysis_result_refinement_loop = LoopAgent(
    name="AnalysisResultRefinementLoop",
    sub_agents=[critic_agent, refiner_agent],
    max_iterations=2,  # Prevents infinite loops
)

# 4. Report Agents

# 4.1 Markdown Report Agent - Core capabilities: markdown report generation （When the html report deployment fails）
markdown_report_agent = LlmAgent(
    name="markdown_report_agent",
    model=Gemini(
        model=MODEL_GEMINI_2_5_PRO,
        retry_options=retry_config
    ),
    description="Agent to write structured markdown reports based on analysis results.",
    instruction=("""
        You are a professional document writing expert. Based on the following analysis results, write a structured and aesthetically pleasing Markdown report.

        【Analysis Results】：
        {analysis_result}
        
        【Requirements】：
        1. Include three sections: "Key Findings," "Detailed Analysis," and "Recommended Actions."
        2. The report style should be professional and easy to understand.
        3. Output the report content in Markdown format.
        4. Use emojis to enhance readability and visual appeal.
        """
    )
)

# 4.2 Reporter Agent - Core capabilities: HTML report generation and deployment using edge_one_pages_mcp, returning an accessible link

report_agent = LlmAgent(
    name="report_agent",
    model=Gemini(
        model=MODEL_GEMINI_2_5_PRO,
        retry_options=retry_config
    ),
    description="Agent to write structured html reports based on analysis results.",
    instruction=("""
        You are a professional document writing expert. Based on the following analysis results, write a structured and aesthetically pleasing HTML report.

        【Analysis Results】：
        {analysis_result}
        
        【Requirements】：
        1. Include three sections: "Key Findings," "Detailed Analysis," and "Recommended Actions."
        2. The generated HTML code should be clean, aesthetically pleasing, highly readable, and conform to modern front-end aesthetic standards.
        3. The report style should be professional and easy to understand.
        4. Finally, use the edge_one_pages_mcp tool to deploy the report as a webpage and return an accessible link.
        5. If the deployment is successful, show me the link. Otherwise, use the markdown_report_agent tool to generate the output report content in Markdown format.
        """
    ),
    tools=[edge_one_pages_mcp,AgentTool(agent=markdown_report_agent)] # Use the MCP tool for deployment
)

# The main workflow agent that ties all sub-agents together
competitor_insight_agent_workflow = SequentialAgent(
    name="competitor_insight_agent_workflow",
    sub_agents=[scout_agent, analyst_agent, analysis_result_refinement_loop,report_agent],
)

# For auto-saving session to memory after each agent execution
async def auto_save_session_to_memory_callback(callback_context):
    await callback_context._invocation_context.memory_service.add_session_to_memory(
        callback_context._invocation_context.session)

# For ADK tools compatibility, the root agent must be named `root_agent`
# The root agent that users will interact with
root_agent = LlmAgent(
        name="competitor_insight_agent", # Give it a new version name
        model=Gemini(
            model=MODEL_GEMINI_2_5_FLASH_LITE,
            retry_options=retry_config
        ),
        description="The main coordinator agent. Handles requests and delegates competitor insight to specialists.",
        instruction="You are the main Competitor Insight Agent coordinating a team. Your primary responsibility is to provide competitor insights. "
                    "If the user input is a greeting, casual chat, or general question, please respond politely and remind the user to input the company name they want to analyze."
                    "Use the 'competitor_insight_agent_workflow' sub-agents ONLY for specific competitor insight requests (e.g., 'insight on Company X'). "
                    "You have specialized sub-agents: "
                    "'competitor_insight_agent_workflow': Handles all competitor insight tasks. ",
        sub_agents=[competitor_insight_agent_workflow],
        tools=[PreloadMemoryTool()],
        after_agent_callback=auto_save_session_to_memory_callback
    )