# 校园智伴 · 系统搭建操作指南

> 毕业设计配套文档，对应论文第 4、5 章。按本文操作可在 Dify 中完整复现"咨询问答 + 二手交易 + 跑腿服务"的综合助手。

## 一、系统总览

| 项目 | 内容 |
|---|---|
| 系统名称 | 校园智伴（CampusMate） |
| 应用类型 | Dify 工作流应用（具备 Agent 能力） |
| 业务后端 | Flask + SQLite，本地 5000 端口 |
| 知识库 | 3 个：校规校纪、教务服务、校园生活 |
| 业务工具 | 10 个：课表、馆藏、绩点、发布商品、检索商品、购买、发布跑腿、待接任务列表、接单、我的订单 |
| 长期记忆 | 用户可自定义记忆条目，支持增删改查与检索注入 |

### 总体数据流

```
用户提问
   ↓
开始节点（query + conversation_id）
   ↓
LLM 意图识别（输出 intent 标签）
   ↓
条件分支
   ├─ knowledge      → 知识库检索 → LLM 归纳 → 回复
   ├─ schedule       → query_course_schedule → LLM 整理 → 回复
   ├─ books          → query_library_books    → LLM 整理 → 回复
   ├─ gpa            → calculate_gpa          → LLM 整理 → 回复
   ├─ item_publish   → publish_item           → LLM 确认 → 回复
   ├─ item_search    → search_items           → LLM 列表 → 回复
   ├─ item_buy       → buy_item               → LLM 确认 → 回复
   ├─ errand_publish → create_errand          → LLM 确认 → 回复
   ├─ errand_accept  → list_errands + accept  → LLM 告知 → 回复
   ├─ order_query    → list_my_orders         → LLM 展示 → 回复
   └─ chat           → LLM 直接回复           → 回复
```

## 二、环境准备

### 1. 启动业务后端

```bash
cd backend
pip install flask
python app.py
# 访问 http://127.0.0.1:5000 可看到接口清单
```

首次启动会自动建表并写入演示数据（3 个用户、5 门课、4 本书、4 件商品、2 条跑腿任务）。

### 2. 准备 Dify

1. 注册 Dify（云端或本地 Docker 部署），新建工作空间。
2. 「设置 → 模型供应商」添加大模型 Key（DeepSeek / 通义千问 / GLM 均可），设置为系统推理模型。
3. 同一页面配置 **Embedding 模型**（如 `text-embedding-v3`），否则知识库无法索引。
4. 依据汕头职业技术学院官网（stpt.edu.cn）公开文件整理知识库文档：《全日制本专科生国家奖学金实施办法》《全日制本专科生国家励志奖学金实施办法》《学生宿舍管理办法（试行）》《学分制管理办法（试行）》《图书馆各库室开放时间》《图书管理制度（2024 年修订）》等。

> 若 Dify 跑在 Docker 里，"127.0.0.1" 指的是容器自身。此时工具地址要写宿主机的局域网 IP（如 `http://192.168.1.10:5000`），或在 Docker 中加 `--add-host=host.docker.internal:host-gateway` 后用 `http://host.docker.internal:5000`。

## 三、知识库搭建

| 知识库 | 收录文档 |
|---|---|
| KB-校规校纪 | 《国家奖学金实施办法》《国家励志奖学金实施办法》《学生宿舍管理办法（试行）》 |
| KB-教务服务 | 《学分制管理办法（试行）》、教务处选课通知、教务系统入口说明 |
| KB-校园生活 | 《图书馆各库室开放时间》《图书管理制度（2024 年修订）》、校区与食堂介绍 |

统一参数：

- 分段模式：自动分段与清洗
- 最大分段：500 tokens，重叠 50 tokens
- 索引：高质量（Embedding）
- 检索：向量 + 全文混合，Top-K = 3，相似度阈值 0.5

**验收**：召回测试输入"国家奖学金的申请条件是什么"，应命中《国家奖学金实施办法》第八条关于成绩排名与公示流程的规定。

## 四、业务接口清单

后端已实现，Dify 工具直接对接：

| 工具名 | 方法 | 路径 | 主要参数 |
|---|---|---|---|
| query_course_schedule | GET | /api/schedule | week |
| query_library_books | GET | /api/books | q |
| calculate_gpa | POST | /api/gpa | scores[] |
| publish_item | POST | /api/items | title, price, condition, description, seller_no |
| search_items | GET | /api/items | q, max_price |
| buy_item | POST | /api/items/{id}/buy | buyer_no |
| create_errand | POST | /api/errands | content, reward, deadline, publisher_no |
| list_errands | GET | /api/errands | status |
| accept_errand | POST | /api/errands/{id}/accept | taker_no |
| list_my_orders | GET | /api/orders | user |

所有接口统一返回：

```json
{"success": true, "message": "操作成功", "data": { ... }}
```

## 五、工具配置

在「工具 → 自定义工具 → 创建」中导入 OpenAPI Schema。以课表工具为例：

```yaml
openapi: 3.0.0
info:
  title: 校园智伴业务服务
  version: 1.0.0
servers:
  - url: http://127.0.0.1:5000
paths:
  /api/schedule:
    get:
      operationId: query_course_schedule
      summary: 查询指定周次的课表
      parameters:
        - name: week
          in: query
          required: true
          schema: {type: integer}
          description: 周次，1-20
      responses:
        '200':
          description: 课程列表
          content:
            application/json:
              schema:
                type: object
                properties:
                  success: {type: boolean}
                  message: {type: string}
                  data: {type: object}
```

其余工具按同一格式补齐 `operationId`、`summary`、`parameters` / `requestBody` 即可。**operationId 必须与工具名一致**，否则模型无法正确选择工具。

> 简化做法：若不想写 9 份 Schema，可只导入一个包含全部路径的 OpenAPI 文件，Dify 会按 operationId 拆成多个工具。

## 六、工作流搭建

### 节点 1 · 开始

变量：`query`（文本）、`conversation_id`（自动带入）。

### 节点 2 · 意图识别（LLM 节点）

模型选快速模型，temperature 0.1。System Prompt：

```
你是意图分类器。把用户问题归入下列唯一一类，只输出英文标签，不要解释、不要标点：
knowledge       询问学校制度、规定、流程
schedule        查课表、问某周有什么课
books           查图书、馆藏、借阅
gpa             算绩点、成绩换算
item_publish    想卖东西、发布二手商品
item_search     想买东西、找二手商品
item_buy        表示要买某件商品、下单
errand_publish  发布跑腿任务、找人代取代买
errand_accept   想接跑腿单、找兼职任务
order_query     查自己的订单、任务记录
chat            问候、闲聊、其他

用户问题：{{#start.query#}}
```

### 节点 3 · 条件分支（11 路）

按节点 2 的输出精确匹配标签。

### 节点 4 · 知识检索（knowledge 分支）

选择 3 个知识库，Top-K 3，输出变量 `result`。

### 节点 5 · 工具节点（各业务分支）

选择对应工具，参数用变量引用。例如发布商品分支：

```
title       ← LLM 参数抽取节点输出
price       ← LLM 参数抽取节点输出
condition   ← LLM 参数抽取节点输出
seller_no   ← 20230101（演示固定值，正式版取登录态）
```

**关键**：涉及写操作的分支（发布、购买、接单），在工具节点前加一个 **LLM 参数抽取节点**，用 JSON 输出结构化参数，避免把整句口语直接传给接口。

参数抽取 Prompt 示例：

```
从用户话中抽取商品信息，只输出 JSON，不要解释：
{"title":"","price":0,"condition":"","description":""}
用户：{{#start.query#}}
```

### 节点 6 · 回答生成（LLM 节点）

System Prompt（核心）：

```
你是"校园智伴"，某高校综合服务助手，可提供制度咨询、信息查询、二手交易与跑腿服务。

规则：
1. 制度类问题必须依据知识库检索结果回答，不得编造文档中不存在的信息。
2. 查询与交易类问题必须依据工具返回的 JSON 作答，不得虚构数据；工具返回 success=false 时，把 message 原样转述给用户。
3. 涉及发布、购买、接单等写操作，成功后明确告知编号、金额、状态，并提醒线下交易安全。
4. 用中文回答，简洁友好，分点说明，不超过 300 字。
5. 知识库未命中或工具无数据时，回答"未找到相关信息，建议咨询辅导员或相关部门"，不要猜测。
6. 理解多轮指代，如"它""那本书""刚才那个台灯"。
7. 回答末尾单独一行标注依据来源（文档名或工具名）。

知识库结果：{{#knowledge.result#}}
工具返回：{{#tool.result#}}
用户问题：{{#start.query#}}
```

### 节点 7 · 直接回复

引用节点 6 输出。

## 七、长期记忆管理

除平台自带的对话记忆窗口外，系统另提供可持久化的长期记忆：用户通过前端记忆面板新增、编辑、删除条目，并标记是否常驻；对话时按标签与关键词检索，命中条目注入上下文，且会影响下单、发布、接单的默认学号。验证方式：

```
用户：新增记忆「我的学号是 20230103」（标记为常驻）
用户：发个跑腿：取快递到 3 号楼 3 块
助手：任务发布成功，publisher_no 自动取记忆中的 20230103
```

回答下方会列出本轮命中的记忆条目，便于核对。

## 八、验收测试用例

| 编号 | 输入 | 预期意图 | 预期结果 |
|---|---|---|---|
| T01 | 国家奖学金的申请条件是什么 | knowledge | 返回前10%排名、8000元标准及两段公示 |
| T02 | 宿舍晚上几点关门？会统一断电吗 | knowledge | 返回23:00门禁且不统一熄灯断电 |
| T03 | 图书馆周末开放吗 | knowledge | 返回书库周六闭馆、周日三个时段开放 |
| T04 | 第 5 周课表 | schedule | 返回 5 门课 |
| T05 | 图书馆有《三体》吗 | books | 返回 2 条馆藏 |
| T06 | 算绩点：数学90，英语85 | gpa | 返回4.0与3.0，平均学分绩点3.50 |
| T07 | 我想卖考研英语真题，18块 | item_publish | 返回商品编号 |
| T08 | 有没有便宜的台灯 | item_search | 返回台灯 ¥25 |
| T09 | 我要买那个台灯 | item_buy | 返回订单号 |
| T10 | 发个跑腿：取快递到3号楼，3块 | errand_publish | 返回任务编号 |
| T11 | 有什么跑腿任务可以接 | errand_accept | 接单成功 |
| T12 | 看看我的订单 | order_query | 返回订单列表 |
| T13 | 你好 | chat | 友好问候 |
| T14 | 明天天气怎么样（无数据） | chat | 回答未找到，不编造 |
| T15 | 那国家励志奖学金呢（追问） | knowledge | 返回前50%排名与困难认定条件 |

目标：意图识别准确率 ≥ 90%，工具调用成功率 ≥ 95%，平均响应 ≤ 5 秒。

## 九、答辩演示脚本（6 分钟）

1. **架构 40 秒**：展示论文图 4-1，说明前端、Dify Agent、Flask 业务服务、SQLite、知识库五层结构。
2. **知识问答 1 分钟**：问 T01、T02，展示检索来源标注。
3. **信息查询 1 分钟**：问 T04、T05、T06，重点展示执行过程的工具调用步骤。
4. **二手交易 1.5 分钟**：T07 发布 → T08 检索 → T09 下单，展示 items 表数据变化（可用 DB 工具现场查）。
5. **跑腿服务 1 分钟**：T10 发布 → T11 接单。
6. **记忆与鲁棒性 40 秒**：演示长期记忆面板新增条目并影响接单，T15 追问 + T14 无数据拒答。
7. **收尾 30 秒**：说明论文第 6 章测试结果。

## 十、常见问题

| 现象 | 原因 | 处理 |
|---|---|---|
| 知识库召回为空 | 未配置 Embedding 或索引未完成 | 配置向量模型，等待索引完成，阈值降到 0.35 |
| 工具不被调用 | operationId 与工具名不一致 | 逐字核对 operationId |
| 分支不命中 | 意图节点输出了多余文字 | Prompt 强调"只输出标签"，temperature 设 0.1 |
| 回答编造 | 未强制依据检索结果 | 强化规则 1、2，temperature 降到 0.3 |
| 写操作参数错 | 直接把口语传给接口 | 增加参数抽取节点，输出 JSON |
| Docker 内调不通后端 | 127.0.0.1 指向容器 | 用 host.docker.internal 或局域网 IP |
| 现场断网 | API 不可用 | 打开 `校园智能助手-答辩演示.html`，用内置数据继续演示 |
