# 🎓 校园智伴 CampusMate · AI 校园助手

毕业设计配套项目：一个基于 Dify 工作流构建、具备 Agent 能力的校园综合助手，覆盖 **咨询问答 + 二手交易 + 跑腿服务** 三大场景。

## 🏗️ 系统架构

| 项目 | 内容 |
|---|---|
| 应用类型 | Dify 工作流应用（具备 Agent 能力） |
| 业务后端 | Flask + SQLite，本地 5000 端口 |
| 知识库 | 3 个：校规校纪、教务服务、校园生活 |
| 业务工具 | 10 个：课表、馆藏、绩点、发布/检索/购买商品、发布/接单跑腿、订单查询 |
| 长期记忆 | 用户可自定义记忆条目，支持增删改查与检索注入 |

## 🔄 数据流

```
用户提问
   → 开始节点（query + conversation_id）
   → LLM 意图识别（输出 intent 标签）
   → 条件分支
      ├─ knowledge  → 知识库检索 → LLM 归纳 → 回复
      ├─ schedule   → 课表查询   → LLM 整理 → 回复
      ├─ books      → 馆藏检索   → LLM 整理 → 回复
      ├─ gpa        → 绩点计算   → LLM 整理 → 回复
      ├─ item_*     → 二手交易工具 → LLM 确认 → 回复
      ├─ errand_*   → 跑腿服务工具 → LLM 确认 → 回复
      └─ chat       → LLM 直接回复
```

## 🚀 本地运行

```bash
# 1. 启动业务后端
cd backend
pip install flask
python app.py
# 默认地址 http://127.0.0.1:5000

# 2. 在 Dify 中导入工作流，配置自定义工具指向本地后端
# 详细步骤见《Dify搭建操作指南.md》
```

## 📁 项目结构

```
campusmate/
├── backend/
│   └── app.py                  # Flask 业务服务（为 Dify 自定义工具提供数据）
├── Dify搭建操作指南.md          # 完整搭建复现文档（对应论文第 4、5 章）
└── 校园智能助手-答辩演示.html    # 答辩演示页面
```

## 📖 文档

- [Dify 搭建操作指南](Dify搭建操作指南.md) — 从零复现完整助手系统

---

Made with ❤️ by [罗文凯 / tukuai666](https://github.com/tukuai666)
