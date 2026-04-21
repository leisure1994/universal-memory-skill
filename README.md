# Universal Memory Skill

通用跨会话持久记忆服务 —— 让任何 Agent 都拥有长期记忆。

## 核心能力

- **记忆存储**：结构化存储任意实体的对话历史、偏好、决策记录
- **检索查询**：按时间、类型、来源、情感快速检索
- **自动巩固**：定时压缩旧记忆，提炼为高权重常识
- **跨会话持久**：会话结束后记忆不丢失，下次自动加载
- **人格快照**：存储并恢复 Agent 的人格状态

## 用法

```python
from scripts.memory_manager import MemoryManager

memory = MemoryManager(entity_id="user_123")
memory.remember({
    "type": "preference",
    "content": "喜欢无糖咖啡",
    "weight": 0.8
})

# 检索
results = memory.recall(query="咖啡", limit=5)
```

## 赞助

- 爱发电: https://ifdian.net/a/leisure1994

## License

MIT
