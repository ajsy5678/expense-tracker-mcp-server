from fastmcp import FastMCP
import random
import os
import json
import sqlite3

mcp = FastMCP("simple calculator server")

@mcp.tool
def add(a : int, b : int) -> int : 
    """add two integers together.

    args : 
        a : first number
        b : second number

    Returns :
        sum of a and b
    """

    return a + b

@mcp.tool
def random_number(min_val : int = 1, max_val : int = 100) -> int : 
    """Generate a random number within a range.
    
    args : 
            min_val : lower limit of range (default: 1)
            max_val : upper limit of range (default: 100)
    
    Returns :
        sum of a and b
    """

    return random.randint(min_val, max_val)

@mcp.resource("info://sever")
def server_info() -> str:
    """get information about the server"""
    info = {
        'name' : "simple calculator server",
        'version' : "1.0.0",
        'description' : "A basic MCP server with math tools",
        "tools" : ["add", "random_number"],
        "author" : "ajsy"
    }
    return json.dumps(info, indent=2)

#start the server

if __name__ == "__main__":
    mcp.run(transport="http", host="0.0.0.0", port=8000)
    #for http transport :
    # we have to give info of our server in run parameters

# commands to run :
# fastmcp run server.py --transport http --host 0.0.0.0 --port 8000 
# OR 
# uv run srver.py