# /// script
# requires-python = ">=3.11"
# dependencies = ["mcp==1.30.0"]
# ///
"""Verify the actual stdio documentation tool with an isolated index and registry."""
import asyncio
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    root = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary)
        index = {'schemaVersion': 1, 'version': {'projectId': 'test-project', 'sourceCommit': 'a'*40},
                 'pages': [{'id': 'home'}], 'requirements': [{'id': 'REQ-1'}],
                 'annotations': [{'key': 'REQ-1/A', 'requirementId': 'REQ-1', 'pageId': 'home', 'status': 'active', 'lifetime': 'requirement'}]}
        content = json.dumps(index).encode()
        (folder/'index.json').write_bytes(content)
        registry = {'version': 1, 'projects': {'test': {'documentation': {'path': str(folder/'index.json'), 'sha256': hashlib.sha256(content).hexdigest(), 'projectId': 'test-project'}}}}
        (folder/'registry.json').write_text(json.dumps(registry), encoding='utf-8')
        params = StdioServerParameters(command=sys.executable, args=[str(root/'scripts/prototype_mcp.py')], env={**os.environ, 'SINGULARITY_PROTOTYPE_CONFIG': str(folder/'registry.json')})
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                listing = (await session.list_tools()).tools
                tool = next(t for t in listing if t.name == 'prototype_documentation')
                assert tool.annotations.readOnlyHint
                result = await session.call_tool(tool.name, {'project':'test','source_commit':'a'*40,'requirement_id':'REQ-1'})
                assert not result.isError
                value = result.structuredContent or json.loads(result.content[0].text)
                assert value['annotations'][0]['key'] == 'REQ-1/A'
                wrong = await session.call_tool(tool.name, {'project':'test','source_commit':'b'*40})
                assert wrong.isError
                (folder/'index.json').write_text('{}',encoding='utf-8')
                changed = await session.call_tool(tool.name, {'project':'test','source_commit':'a'*40})
                assert changed.isError
                print(json.dumps({'passed':True,'toolCount':len(listing),'verified':['stdio discovery','fixed read','version rejection','digest rejection']}))

asyncio.run(main())
