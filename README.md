# Concert Trip Agent - 多 Agent 演唱会行程规划系统

基于 LangGraph 的多 Agent 行程规划系统：用户输入一句话需求，自动生成“演出场次 + 机票 + 酒店”的完整行程方案，重点解决原生自主 Agent 的跳步、工具乱序调用与任务提前终止问题。

## 项目解决什么问题

开放式对话 Agent 做行程规划时容易出现：
1. 跳步：信息没收集全就开始搜索；
2. 工具乱序调用：航班/酒店/演出查询顺序不可控；
3. 任务提前终止：中间结果没汇总就结束。

本项目用 LangGraph `StateGraph` 把开放式对话重构为可控固定工作流，并通过多个子 Agent + MCP 工具完成真实查询。

## 架构

```text
用户一句话需求
  ↓
llm_node：提取出发地 / 预算 / 歌手 / 城市
  ↓
router 条件路由
  ├─ 信息不全 → ask_user（口语化追问）
  └─ 信息齐全 → search_show（sing_agent + Tavily）
                  ↓
              show_agree：选出最匹配场次
                  ↓
        ┌─────────┴─────────┐
        ↓                   ↓
 search_flights      search_venue_and_hotel
 (travel_agent +     (reference_agent +
  MCP: Kiwi/time)     SQLite 资料库)
        ↓                   ↓
        └─────────┬─────────┘
                  ↓
              summarize：生成最终行程与预算
```

## 技术栈

编排：LangGraph（StateGraph、条件边、并行节点、终止判定）
模型：通义千问（通过 OpenAI 兼容接口初始化）
工具与协议：MCP（Kiwi 航班 + time server）、Tavily Search、SQLite
子 Agent：sing_agent、travel_agent、reference_agent
环境：Python、python-dotenv 

## 项目结构

config.py：环境变量与模型初始化
tools_agents.py：MCP / Tavily / SQLite 工具与三个子 Agent
workflow.py：State、节点函数、路由、StateGraph 组装
run.py：命令行入口
演唱会.ipynb：原始实验记录（可选保留）

## 效果与评测

构建 20 组真实需求测试集做回归验证；
任务完成率由约 40% 提升至 100%，可稳定输出端到端行程方案；
通过子 Agent 固定输出格式、状态字段校验和终止判定，降低跳步与提前终止。
