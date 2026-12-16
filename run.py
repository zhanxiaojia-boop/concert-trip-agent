import asyncio
from workflow import build_graph


async def main():
    graph = await build_graph()
    user_message = "我下个月想从北京去上海看周杰伦演唱会，预算3000"
    result = await graph.ainvoke({"user_message": user_message})
    print(result.get("final_plan"))


if __name__ == "__main__":
    asyncio.run(main())
