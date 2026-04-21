# Universal Memory Service - 通用跨会话记忆服务

## 概述

基于 **mempalace 架构** 的通用记忆服务，为任意 Agent 提供长效跨会话记忆能力。

支持四层记忆强度（L1瞬时 → L4核心），自动巩固与遗忘，智能检索与联想，云端同步与共享。

## 安装

```bash
# 克隆到技能目录
git clone https://github.com/leisure1994/universal-memory-skill.git

# 或复制到 OpenClaw 技能目录
cp -r universal-memory-skill ~/.openclaw/skills/
```

## 核心特性

- **四层记忆强度**: L1(24h遗忘) → L2(7天降级) → L3(90天降级) → L4(永久)
- **自动巩固**: 多次访问自动升级记忆层级
- **智能衰减**: 未访问记忆自动降级/遗忘
- **多维度检索**: 关联ID、类型、时间、情感、标签、内容模糊匹配
- **云端同步**: 支持自定义云端URL的增量同步
- **记忆洞察**: 自动生成记忆统计与画像分析
- **备份恢复**: 完整记忆备份与恢复能力

## 快速开始

```python
from scripts.memory_manager import create_memory_service, MemoryEngram, MemoryLevel

# 创建记忆服务
memory = create_memory_service(
    agent_id="my_agent_001",
    agent_type="personal_assistant"
)

# 编码事件为记忆
engrams = memory.encode({
    "type": "user_preference",
    "preference": "dark_mode",
    "value": True,
    "associations": ["user_001"],
    "tags": ["ui", "preference"]
})

# 检索记忆
results = memory.retrieve({
    "by_associations": ["user_001"],
    "by_tags": ["preference"]
})

# 强化记忆 (用户再次访问时调用)
memory.reinforce(engrams[0].id)

# 生成洞察
insights = memory.generate_insights()
```

## API 参考

### UniversalMemory 类

#### 构造函数
```python
UniversalMemory(
    agent_id: str,              # Agent 唯一标识
    agent_type: str,            # Agent 类型
    memory_dir: str,            # 本地存储目录
    cloud_url: str,             # 云端同步URL (可选)
    cloud_api_key: str          # 云端API密钥 (可选)
)
```

#### 核心方法

| 方法 | 说明 |
|------|------|
| `encode(event, extractors)` | 编码事件为记忆印迹 |
| `store(engram)` | 存储记忆到对应层级 |
| `retrieve(query)` | 检索记忆 (多维度筛选) |
| `retrieve_one(query)` | 检索单个最匹配记忆 |
| `retrieve_recent(limit)` | 获取最近记忆 |
| `reinforce(memory_id)` | 强化记忆 |
| `forget(memory_id)` | 主动遗忘 |
| `decay_check()` | 衰减检查 |
| `generate_insights()` | 生成洞察报告 |
| `export_profile()` | 导出Agent画像 |
| `cloud_sync(direction)` | 云端同步 |
| `backup(dir)` | 备份记忆 |
| `restore(filepath)` | 恢复记忆 |

### MemoryEngram 数据结构

```python
@dataclass
class MemoryEngram:
    id: str                      # 唯一标识
    timestamp: datetime           # 创建时间
    content: dict               # 记忆内容 (任意JSON)
    memory_type: str             # fact/episodic/procedural/semantic
    level: MemoryLevel           # 记忆层级
    reinforcement_count: int     # 强化次数
    last_accessed: datetime      # 最后访问时间
    emotional_valence: float     # 情感值 (-1.0 ~ 1.0)
    associations: List[str]      # 关联ID列表
    source: str                  # 来源
    tags: List[str]             # 自定义标签
```

## 检索查询语法

```python
# 按关联ID
memory.retrieve({"by_associations": ["user_001", "order_123"]})

# 按类型
memory.retrieve({"by_type": "episodic"})
memory.retrieve({"by_type": MemoryLevel.L4_CORE})  # 按层级

# 按时间范围
memory.retrieve({
    "by_time_range": (datetime(2026, 1, 1), datetime.now())
})

# 按情感
memory.retrieve({"by_emotion": "positive"})  # positive/negative/neutral

# 按标签
memory.retrieve({"by_tags": ["important", "urgent"]})

# 内容模糊匹配
memory.retrieve({"by_content_contains": "密码"})

# 组合查询 (AND逻辑)
memory.retrieve({
    "by_associations": ["user_001"],
    "by_tags": ["preference"],
    "by_emotion": "positive"
})
```

## 云端同步

```python
# 配置云端 (环境变量或构造函数)
import os
os.environ["MEMORY_CLOUD_URL"] = "https://memory-api.example.com"
os.environ["MEMORY_API_KEY"] = "your-api-key"

# 创建带云端同步的记忆服务
memory = create_memory_service(
    agent_id="agent_001",
    cloud_url="https://memory-api.example.com",
    cloud_api_key="your-api-key"
)

# 双向同步
result = await memory.cloud_sync(direction="bidirectional")

# 获取共享记忆
shared = await memory.fetch_shared_memory(topic="restaurant_reviews", limit=10)
```

## 自定义提取器

```python
# 定义自定义记忆提取器
def my_extractor(episode: dict) -> List[MemoryEngram]:
    engrams = []
    
    # 提取订单信息
    if "order" in episode:
        for item in episode["order"]:
            engrams.append(MemoryEngram(
                id=hashlib.sha256(f"order_{item['id']}".encode()).hexdigest()[:16],
                timestamp=datetime.now(),
                content={"type": "order_item", **item},
                memory_type="fact",
                associations=[episode.get("user_id"), item["id"]],
                tags=["order", "purchase"]
            ))
    
    return engrams

# 使用自定义提取器
engrams = memory.encode(event, extractors=[my_extractor])
```

## 使用场景示例

### 餐厅助手
```python
memory = create_memory_service("rst_001", "restaurant")
memory.encode({
    "type": "customer_visit",
    "customer_id": "cust_001",
    "order": [{"dish": "水煮鱼", "price": 88}],
    "satisfaction": 0.9,
    "associations": ["cust_001", "table_5"],
    "tags": ["dining", "dinner"]
})
```

### 医疗陪诊
```python
memory = create_memory_service("patient_001", "medical")
memory.encode({
    "type": "medical_record",
    "diagnosis": "hypertension",
    "medication": ["amlodipine"],
    "associations": ["patient_001", "dr_li"],
    "tags": ["medical", "chronic"],
    "emotional_valence": -0.2
})
```

### 个人助手
```python
memory = create_memory_service("user_001", "personal_assistant")
memory.encode({
    "type": "preference",
    "category": "work_hours",
    "value": {"focus_time": "09:00-12:00"},
    "associations": ["user_001"],
    "tags": ["productivity", "routine"]
})
```

## 项目结构

```
universal-memory-skill/
├── scripts/
│   └── memory_manager.py    # 核心记忆服务
├── SKILL.md                 # 本文件
└── README.md                # 项目说明
```

## 许可

MIT License
