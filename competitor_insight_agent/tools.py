from google.adk.tools.mcp_tool import McpToolset, StreamableHTTPConnectionParams

# MCP integration with Everything Server
edge_one_pages_mcp = McpToolset(
    connection_params=StreamableHTTPConnectionParams(
        url="https://mcp-on-edge.edgeone.site/mcp-server",
    ),
)