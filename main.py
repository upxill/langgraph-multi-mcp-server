import asyncio
from langchain_mcp_adapters.client import MultiServerMCPClient
from langgraph.graph import StateGraph, MessagesState, START
from langgraph.prebuilt import ToolNode, tools_condition
from langchain_anthropic import ChatAnthropic


async def main():
    model = ChatAnthropic(model="claude-sonnet-4-5-20250929")

    client = MultiServerMCPClient(
        {
            "math": {
                "url": "http://localhost:8000/mcp",
                "transport": "streamable-http",
            },
            "weather": {
                "url": "http://localhost:8081/mcp",
                "transport": "streamable-http",
            },
        }
    )
    tools = await client.get_tools()

    def call_model(state: MessagesState):
        response = model.bind_tools(tools).invoke(state["messages"])
        return {"messages": response}

    builder = StateGraph(MessagesState)
    builder.add_node(call_model)
    builder.add_node(ToolNode(tools))
    builder.add_edge(START, "call_model")
    builder.add_conditional_edges(
        "call_model",
        tools_condition,
    )
    builder.add_edge("tools", "call_model")
    graph = builder.compile()

    math_response = await graph.ainvoke(
        {"messages": [("user", "what's (3 + 5) x 12?")]}
    )
    print("Math Response:", math_response["messages"][-1].content)

    weather_math_response = await graph.ainvoke(
        {"messages": [("user", "How is weather in Raleigh NC")]}
    )
    print("Math Response:", weather_math_response["messages"][-1].content)


if __name__ == "__main__":
    asyncio.run(main())
