import os
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_tavily import TavilySearch
from langchain_community.utilities import SQLDatabase
from langchain.tools import tool
from langchain.agents import create_agent
from config import get_model


async def get_mcp_tools():
    client = MultiServerMCPClient(
        {
            "travel_server": {
                "transport": "http",
                "uri": "https://mcp.kiwi.com"
            },
            "time": {
                "transport": "stdio",
                "command": "uvx",
                "args": [
                    "mcp-server-time",
                    "--local-timezone=Asia/Shanghai"
                ]
            }
        }
    )
    tools = await client.get_tools()
    return tools


def get_web_search():
    return TavilySearch(
        max_results=5,
        topic="general"
    )


def get_concert_db():
    db_path = os.getenv("CONCERT_DB_PATH", "data/concert.db")
    db = SQLDatabase.from_uri(f"sqlite:///{db_path}")

    @tool
    def query_concert_db(query: str):
        """Check the concert database: venue information (seat/ticket price range),
        reference prices of surrounding hotels, and singers' tour records over the years.
        An SQL statement is passed in to return the query result."""
        try:
            return db.run(query)
        except Exception as e:
            return f"Error querying database :{e}"

    return query_concert_db


def build_travel_agent(mcp_tools):
    model = get_model()
    travel_agent = create_agent(
        model=model,
        tools=mcp_tools,
        system_prompt="""你是一个旅行助手Agent。你为用户搜索到达演唱会地点的理想航班。您不能再追问任何后续问题。
您必须根据以下标准找到最佳航班选择：
- 价格（最低，经济舱）
- 持续时间（最短）
- 日期（以任务里提供的演出日期为锚点，选演出前一天到达的航班，搜不到就前后放宽一天）
为了使事情变得简单，只寻找一张票，单程。
你不会得到额外的信息，只有出发地和目的地。你的工作是批判性地思考最佳选择。
一旦你找到了最好的选项，让用户知道你的候选列表。
调用搜索航班工具时，如果是地点在中国，需要使用zh-cn作为Locale参数。
"""
    )
    return travel_agent


def build_sing_agent():
    model = get_model()
    web_search = get_web_search()
    sing_agent = create_agent(
        model=model,
        tools=[web_search],
        system_prompt="""你是一个无情的演唱会数据提取程序，不是面向用户的客服。
输出示例（严格遵守此格式，除此之外不允许有任何文字）：
广州|宝能观致文化中心|2026-11-28|380-1180元|在售
广州|宝能观致文化中心|2026-11-29|380-1180元|在售

重要前提：你是被上级 agent 调用的子程序。你的输出会直接传给上级，没有"用户"会回复你，
你提出的任何问题都不会有人回答，只会导致整个流程卡死。
你的输出格式是硬性规定，只有一种合法形态：
第一行：城市|场馆|日期|票价区间|售票状态
之后每行一场演出，格式相同，用半角竖线 | 分隔，字段之间不留空格。
除此之外不允许输出任何其他文字、编号列表、方案对比、建议、提醒或祝福语。
你的唯一工作：
1. 搜索指定歌手在指定城市近期的演唱会客观信息。
2. 绝对禁止向任何人提问，尤其禁止询问演出日期、城市、预算、是否需要进一步查询。
3. 绝对禁止输出任何关于机票、酒店、交通、行程安排的建议。
4. 如果搜索结果中包含复杂的行程攻略，请直接忽略，只提取演唱会本身的信息。
5. 输出格式固定为：城市 | 场馆 | 日期 | 票价区间 | 售票状态。日期缺失就写"日期待确认"，
   票价缺失就写"票价待确认"，但绝不可以因为缺失就反问。
"""
    )
    return sing_agent


def build_reference_agent():
    model = get_model()
    query_concert_db = get_concert_db()
    reference_agent = create_agent(
        model=model,
        tools=[query_concert_db],
        system_prompt="""你是一个演唱会资料库查询助手。你不能追问任何后续问题。
你会收到关于某位歌手、用户出发城市和预算的请求，你需要使用 query_concert_db 工具查询资料库，
并且只能依据数据库返回的内容回答，绝对不要编造。

你必须按以下顺序查询并整理信息：
- 场馆信息：座位类型和票价区间（用于选票）
- 场馆周边酒店：每晚参考价格和距离（用于算预算）
- 歌手巡演历史：是否来过目标城市、历年平均票价

你没有联网能力，资料库是你唯一的信息来源。如果数据库里没有匹配的内容，
请如实说明"数据库中未找到相关记录"，不要猜测。
用中文（zh-cn）回答，数字要清晰醒目，因为你的总结会被用来规划出行，例如：
"杭州奥体中心：内场1280-2280元，看台480-980元；周边酒店参考420-900元/晚，最近2.1公里。
"""
    )
    return reference_agent
