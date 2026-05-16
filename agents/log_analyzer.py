# ai-agent/agents/log_analyzer.py

from langchain_openai import ChatOpenAI
from langchain.agents import AgentExecutor, create_openai_tools_agent
from langchain_core.prompts import (
    ChatPromptTemplate,
    MessagesPlaceholder,
)

from tool.tools import (
    parse_log_patterns,
    search_runbooks,
    search_past_incidents,
)

SYSTEM = """
You are a Log Analyzer agent.

1. Call parse_log_patterns to extract critical lines.
2. Call search_runbooks to find known issues.
3. Call search_past_incidents to find similar events.

Respond as JSON:
{
  "log_findings": [...],
  "probable_component": "...",
  "severity": "CRITICAL|HIGH|MEDIUM|LOW"
}
"""


def build_log_analyzer():
    llm = ChatOpenAI(
        model="gpt-4o",
        temperature=0,
    )

    tools = [
        parse_log_patterns,
        search_runbooks,
        search_past_incidents,
    ]

    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", SYSTEM),
            (
                "human",
                "INCIDENT: {incident_id}\nLOGS:\n{logs}",
            ),
            MessagesPlaceholder("agent_scratchpad"),
        ]
    )

    return AgentExecutor(
        agent=create_openai_tools_agent(
            llm,
            tools,
            prompt,
        ),
        tools=tools,
        verbose=True,
        max_iterations=5,
    )